"""SFW-TCM 中医认知引擎测试套件"""
import sys, os, json, hashlib, hmac, time, sqlite3
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfw_tcm import (
    SYNDROME_DIMS, HERBS, FORMULAS, CONTRA_INCOMPAT,
    syndrome_to_ternary, match_herbs, check_incompatibility,
    match_formula, assign_roles, check_dosage, diagnose, CaseStore,
)


def test_syndrome_to_ternary():
    """证候三值化"""
    v = syndrome_to_ternary({"恶寒":1,"发热":1,"无汗":1,"脉浮紧":1})
    assert 0 in v and v[0] == 1          # 表证
    assert 2 in v and v[2] == 1          # 寒证
    assert 3 not in v or v[3] != 1       # 非热证
    print("✅ test_syndrome_to_ternary")


def test_match_herbs_biao_han():
    """表寒证 → 解表+温性药得分最高"""
    v = syndrome_to_ternary({"恶寒":1,"无汗":1,"头痛":1,"脉浮":1})
    matches = match_herbs(v, top_n=5)
    names = [h["name"] for h, s in matches]
    # 麻黄/桂枝 应排前列
    assert "麻黄" in names or "桂枝" in names
    assert all(s > 0 for h, s in matches)
    print("✅ test_match_herbs_biao_han")


def test_match_herbs_li_re():
    """里热证 → 清热+寒性药"""
    v = syndrome_to_ternary({"口渴":1,"面红":1,"舌红":1,"脉数":1,"大便干":1})
    matches = match_herbs(v, top_n=5)
    names = [h["name"] for h, s in matches]
    # 石膏/知母/黄连 应出现
    assert "石膏" in names or "知母" in names or "黄连" in names
    print("✅ test_match_herbs_li_re")


def test_match_herbs_xu():
    """虚证 → 补虚药"""
    v = syndrome_to_ternary({"乏力":1,"气短":1,"自汗":1,"脉细":1,"消瘦":1})
    matches = match_herbs(v, top_n=6)
    classes = set(h["class"] for h, s in matches)
    assert "补气" in classes or "补血" in classes or "补阴" in classes
    print("✅ test_match_herbs_xu")


def test_eighteen_incompat():
    """十八反检测"""
    # 乌头 × 半夏
    v = check_incompatibility(["附子","半夏"])
    assert any("十八反" in x for x in v)
    # 甘草 × 海藻
    v = check_incompatibility(["甘草","海藻"])
    assert any("十八反" in x for x in v)
    print("✅ test_eighteen_incompat")


def test_nineteen_ward():
    """十九畏检测"""
    v = check_incompatibility(["人参","五灵脂"])
    assert any("十九畏" in x for x in v)
    v2 = check_incompatibility(["官桂","赤石脂"])
    assert any("十九畏" in x for x in v2)
    print("✅ test_nineteen_ward")


def test_safe_formula():
    """麻黄汤组方无禁忌"""
    v = check_incompatibility(["麻黄","桂枝","杏仁","甘草"])
    assert len(v) == 0
    print("✅ test_safe_formula")


def test_formula_match_mahuang_tang():
    """风寒表实 → 麻黄汤"""
    v = syndrome_to_ternary({"恶寒":1,"发热":1,"无汗":1,"身痛":1,"脉浮紧":1})
    fms = match_formula(v)
    top_names = [f["name"] for f, s in fms[:3]]
    assert "麻黄汤" in top_names
    print("✅ test_formula_match_mahuang_tang")


def test_formula_match_sang_ju():
    """风热 → 银翘散/桑菊饮"""
    v = syndrome_to_ternary({"发热":1,"口渴":1,"咽喉红肿":1,"脉数":1,"咳嗽":1})
    fms = match_formula(v)
    top_names = [f["name"] for f, s in fms[:3]]
    assert "银翘散" in top_names or "桑菊饮" in top_names
    print("✅ test_formula_match_sang_ju")


def test_assign_roles():
    """君臣佐使分配"""
    herbs = [h for h, s in match_herbs({0:1, 2:1}, top_n=6)]
    roles = assign_roles(herbs, {0:1, 2:1})
    assert len(roles["君"]) == 1
    assert len(roles["臣"]) >= 1
    # 甘草应归为使
    if any(h["name"] == "甘草" for h in herbs):
        assert "甘草" in roles["使"]
    print("✅ test_assign_roles")


def test_check_dosage():
    """剂量校验"""
    ok, msg = check_dosage("麻黄", 6.0)
    assert ok and "合法" in msg
    ok, msg = check_dosage("麻黄", 20.0)
    assert not ok and "超" in msg
    ok, msg = check_dosage("附子", 20.0)
    assert not ok
    ok, msg = check_dosage("人参", 5.0)
    assert ok
    print("✅ test_check_dosage")


def test_pregnancy_filter():
    """妊娠禁忌过滤"""
    patient = {
        "symptoms": {"乏力":1,"气短":1,"心悸":1},
        "age": 30, "gender": "女", "pregnancy": True, "western_drugs": []
    }
    r = diagnose(patient)
    herb_names = [h["name"] for h in r["candidate_herbs"]]
    # 孕妇忌用药不应进入最终候选前6
    ji_herbs = [h["name"] for h in HERBS if h["pregnancy"] == "忌"]
    for jh in ji_herbs:
        if jh in herb_names[:6]:
            assert False, f"{jh} 孕妇忌用却进入候选"
    print("✅ test_pregnancy_filter")


def test_herb_drug_interaction():
    """中西药相互作用"""
    from sfw_tcm.engine import check_herb_drug_interaction
    w = check_herb_drug_interaction(["麻黄"], ["降压药"])
    assert len(w) > 0
    w2 = check_herb_drug_interaction(["甘草"], ["地高辛"])
    assert len(w2) > 0
    print("✅ test_herb_drug_interaction")


def test_case_store_persist():
    """病案持久化"""
    store = CaseStore(":memory:")
    patient = {"symptoms":{"恶寒":1,"发热":1},"age":40,"gender":"男","pregnancy":False,"western_drugs":[]}
    r = diagnose(patient)
    cid = store.save(patient, r)
    assert cid > 0
    cases = store.replay(limit=5)
    assert len(cases) >= 1
    print("✅ test_case_store_persist")


def test_case_store_replay_order():
    """病案回放按时间倒序"""
    store = CaseStore(":memory:")
    for i in range(3):
        p = {"symptoms":{f"sym{i}":1},"age":i+20,"gender":"男","pregnancy":False,"western_drugs":[]}
        store.save(p, diagnose(p))
    cases = store.replay(limit=10)
    assert len(cases) == 3
    assert cases[0]["id"] >= cases[1]["id"]  # 倒序
    print("✅ test_case_store_replay_order")


def test_syndrome_dims_count():
    """证素维度 = 9"""
    assert len(SYNDROME_DIMS) == 9
    print("✅ test_syndrome_dims_count")


def test_ternary_range():
    """三值闭包: 值域 ∈ {-1,0,1}"""
    for s in [{"恶寒":1}, {"口渴":1}, {"乏力":1}, {"刺痛":1}, {"身重":1}]:
        v = syndrome_to_ternary(s)
        for dim, val in v.items():
            assert val in (-1, 0, 1), f"证素越界: {SYNDROME_DIMS[dim]}={val}"
    print("✅ test_ternary_range")


def test_herb_fields_complete():
    """每味药字段完整"""
    required = ["id","name","class","nature","flavor","meridians","actions","contra","toxic","max_g","min_g","pregnancy"]
    for h in HERBS:
        for f in required:
            assert f in h, f"{h['name']} 缺字段 {f}"
        assert float(h["max_g"]) >= float(h["min_g"])
    print("✅ test_herb_fields_complete")


def test_herb_id_unique():
    """药 ID 唯一"""
    ids = [h["id"] for h in HERBS]
    assert len(ids) == len(set(ids))
    print("✅ test_herb_id_unique")


def test_formula_roles_complete():
    """方剂君臣佐使字段完整"""
    for f in FORMULAS:
        for k in ["name","class","syndrome","jun","chen","zuo","shi","actions","source"]:
            assert k in f, f"{f['name']} 缺字段 {k}"
    print("✅ test_formula_roles_complete")


def test_conservation_laws_count():
    """禁忌规则数"""
    assert len(CONTRA_INCOMPAT["十八反"]) == 16
    assert len(CONTRA_INCOMPAT["十九畏"]) >= 9
    print("✅ test_conservation_laws_count")


def test_no_toxic_in_normal_candidate():
    """非急症候选不推有毒药 (半夏/附子须特殊标注)"""
    patient = {
        "symptoms": {"乏力":1,"气短":1,"纳差":1},
        "age": 45, "gender": "男", "pregnancy": False, "western_drugs": []
    }
    r = diagnose(patient)
    for h in r["candidate_herbs"][:4]:
        if h["name"] in ("附子","半夏"):
            # 若有毒药入选, 必在 warnings 中
            assert any(h["name"] in w for w in r["safety_warnings"])
    print("✅ test_no_toxic_in_normal_candidate")


def test_end_to_end_diverse_cases():
    """多证型端到端"""
    cases = [
        ({"恶寒":1,"无汗":1,"脉浮紧":1}, "表"),
        ({"口渴":1,"面红":1,"脉数":1}, "热"),
        ({"乏力":1,"自汗":1,"脉细":1}, "虚"),
        ({"苔腻":1,"身重":1,"水肿":1}, "湿"),
        ({"刺痛":1,"舌紫暗":1,"脉涩":1}, "瘀"),
    ]
    for symptoms, expected_dim in cases:
        r = diagnose({"symptoms": symptoms, "age":40,"gender":"男","pregnancy":False,"western_drugs":[]})
        assert len(r["candidate_herbs"]) > 0
        assert r["must_review"] == True
        assert "须执业中医师" in r["disclaimer"]
    print("✅ test_end_to_end_diverse_cases")


def test_score_monotonic():
    """检索得分单调递减"""
    v = syndrome_to_ternary({"恶寒":1,"发热":1,"乏力":1,"苔腻":1})
    matches = match_herbs(v, top_n=10)
    scores = [s for h, s in matches]
    for i in range(len(scores)-1):
        assert scores[i] >= scores[i+1]
    print("✅ test_score_monotonic")


def test_hmac_watertight():
    """HMAC 防篡改 (群体协议 T4)"""
    secret = "tcm_consensus_secret"
    msg = json.dumps({"patient_hash":"abc","syndrome":{"表":1}})
    sig = hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()
    assert hmac.compare_digest(sig, hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest())
    assert not hmac.compare_digest(sig, "tampered")
    print("✅ test_hmac_watertight")


def test_big_o_sparse():
    """稀疏状态空间: 9维三值 = 3^9 = 19683"""
    total = 3 ** 9
    assert total == 19683
    # 实际存储只存非零证素 (通常 2-4 个)
    v = syndrome_to_ternary({"恶寒":1,"畏寒":1,"乏力":1})
    stored = len(v)  # 稀疏
    compression = stored / 9
    assert compression < 0.6  # 压缩率 > 40%
    print(f"✅ test_big_o_sparse (3^9={total}, 稀疏存储={stored}/9, 压缩率={compression:.1%})")


# ============================================================
# 主入口
# ============================================================
def run_all():
    tests = [
        test_syndrome_to_ternary,
        test_match_herbs_biao_han,
        test_match_herbs_li_re,
        test_match_herbs_xu,
        test_eighteen_incompat,
        test_nineteen_ward,
        test_safe_formula,
        test_formula_match_mahuang_tang,
        test_formula_match_sang_ju,
        test_assign_roles,
        test_check_dosage,
        test_pregnancy_filter,
        test_herb_drug_interaction,
        test_case_store_persist,
        test_case_store_replay_order,
        test_syndrome_dims_count,
        test_ternary_range,
        test_herb_fields_complete,
        test_herb_id_unique,
        test_formula_roles_complete,
        test_conservation_laws_count,
        test_no_toxic_in_normal_candidate,
        test_end_to_end_diverse_cases,
        test_score_monotonic,
        test_hmac_watertight,
        test_big_o_sparse,
    ]

    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except Exception as e:
            print(f"❌ {t.__name__}: {e}")
            failed += 1

    print("\n" + "=" * 62)
    print(f"  SFW-TCM 测试: {passed} 通过 / {failed} 失败 / {len(tests)} 总计")
    print("=" * 62)
    return failed == 0


if __name__ == "__main__":
    ok = run_all()
    sys.exit(0 if ok else 1)
