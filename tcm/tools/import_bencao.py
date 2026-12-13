"""SFW-TCM 本草典导入器

将本草典 herbs.json (365味, CC BY-SA 4.0) 导入并合并入 engine.py HERBS

用法:
  make fetch-bencao        # 下载 herbs.json
  python tools/import_bencao.py herbs_bencao.json

字段映射 (本草典 → SFW-TCM):
  本草典字段                 SFW-TCM HERBS 字段
  name                    → name
  pinyin                  → pinyin
  category (功效分类)       → class (需映射)
  properties (性味)         → nature (取主性) + flavor (取味)
  meridian (归经)          → meridians
  functions (功效)         → actions
  indications (主治)       → actions 补充
  contraindications (禁忌) → contra
  dosage (用量)            → max_g / min_g (解析区间)
  pregnancy               → pregnancy (需推断)
  toxicity                → toxic (需推断)

许可: CC BY-SA 4.0
来源: https://github.com/hanxi/yaowang 或 Open-FDC/bencao-dian
"""
import sys, os, json, re, hashlib

# 性味 → nature 主性
NATURE_MAP = {
    "大寒": "大寒", "寒": "寒", "微寒": "微寒",
    "凉": "凉", "平": "平",
    "微温": "微温", "温": "温", "热": "热", "大热": "大热",
}

# 功效分类 → class (18 类)
CATEGORY_MAP = {
    # 解表
    "解表药": "解表", "发散风寒药": "解表", "发散风热药": "解表",
    # 清热
    "清热药": "清热", "清热泻火药": "清热", "清热燥湿药": "清热",
    "清热凉血药": "清热", "清热解毒药": "清热", "清虚热药": "清热",
    # 泻下
    "泻下药": "泻下", "攻下药": "泻下", "润下药": "泻下", "峻下逐水药": "泻下",
    # 祛风湿
    "祛风湿药": "祛风湿", "祛风寒湿药": "祛风湿", "祛风湿热药": "祛风湿", "祛风湿强筋骨药": "祛风湿",
    # 化湿
    "化湿药": "化湿",
    # 利水
    "利水渗湿药": "利水", "利水消肿药": "利水", "利尿通淋药": "利水", "利湿退黄药": "利水",
    # 温里
    "温里药": "温里",
    # 理气
    "理气药": "理气",
    # 消食
    "消食药": "消食",
    # 驱虫
    "驱虫药": "驱虫",
    # 止血
    "止血药": "止血", "凉血止血药": "止血", "化瘀止血药": "止血", "收敛止血药": "止血", "温经止血药": "止血",
    # 活血
    "活血化瘀药": "活血", "活血止痛药": "活血", "活血调经药": "活血", "活血疗伤药": "活血", "破血消癥药": "活血",
    # 化痰
    "化痰止咳平喘药": "化痰", "温化寒痰药": "化痰", "清化热痰药": "化痰", "止咳平喘药": "化痰",
    # 安神
    "安神药": "安神", "重镇安神药": "安神", "养心安神药": "安神",
    # 平肝
    "平肝息风药": "平肝", "平抑肝阳药": "平肝", "息风止痉药": "平肝",
    # 开窍
    "开窍药": "开窍",
    # 补虚
    "补虚药": "补气", "补气药": "补气", "补阳药": "补阳", "补血药": "补血", "补阴药": "补阴",
    # 收涩
    "收涩药": "收涩", "固表止汗药": "收涩", "敛肺涩肠药": "收涩", "固精缩尿止带药": "收涩",
    # 涌吐
    "涌吐药": "涌吐",
    # 攻毒
    "攻毒杀虫止痒药": "攻毒", "拔毒化腐生肌药": "攻毒",
    # 其他
    "其他": "其他",
}

# 有毒药材 (需炮制/控量)
KNOWN_TOXIC = {
    "附子", "乌头", "天雄", "草乌", "川乌", "半夏", "南星", "禹白附",
    "白附子", "天南星", "巴豆", "千金子", "大戟", "甘遂", "芫花",
    "商陆", "牵牛子", "马钱子", "斑蝥", "蜈蚣", "全蝎", "守宫",
    "蟾酥", "雄黄", "砒石", "轻粉", "朱砂", "铅丹", "皂矾",
    "藤黄", "木鳖子", "大风子", "相思子", "蓖麻子", "雷公藤",
    "昆明山海棠", "雷公藤", "狼毒", "洋金花", "闹阳花", "生漆",
    "土荆皮", "苦楝皮", "川楝子", "贯众", "藜芦", "常山",
    "瓜蒂", "胆矾", "硫黄", "白矾",
}

# 孕妇忌用
PREGNANCY_JI = {
    "附子", "乌头", "天雄", "草乌", "川乌", "巴豆", "千金子", "大戟",
    "甘遂", "芫花", "商陆", "牵牛子", "马钱子", "斑蝥", "蜈蚣",
    "全蝎", "蟾酥", "雄黄", "砒石", "轻粉", "朱砂", "铅丹",
    "莪术", "三棱", "水蛭", "虻虫", "穿山甲", "大黄", "芒硝",
    "枳实", "厚朴", "桃仁", "红花", "牛膝", "肉桂", "干姜",
    "吴茱萸", "附子", "干姜", "通草", "瞿麦", "薏苡仁", "半夏",
    "南星", "皂荚", "藜芦", "常山", "瓜蒂", "麝香", "牛黄",
}

# 孕妇慎用
PREGNANCY_SHEN = {
    "大黄", "芒硝", "枳实", "桃仁", "红花", "牛膝", "薏苡仁",
    "肉桂", "干姜", "附子", "黄连", "黄柏", "黄芩", "牡丹皮",
    "赤芍", "丹参", "当归", "川芎", "白芍", "熟地", "阿胶",
}


def parse_nature_flavor(properties: str) -> Tuple[str, str]:
    """解析 '性寒，味苦' → ('寒', '苦')"""
    nature = "平"
    flavor = ""
    if not properties:
        return nature, flavor
    # 性
    for k, v in NATURE_MAP.items():
        if f"性{k}" in properties or properties.startswith(k):
            nature = v
            break
    # 味
    m = re.search(r"味([^\s,，。；;、]+)", properties)
    if m:
        flavor = m.group(1)
    else:
        # 尝试直接匹配 辛苦甘酸咸
        for f in ["苦","辛","甘","酸","咸","淡","涩"]:
            if f in properties:
                flavor += f
    return nature, flavor


def parse_dosage(dosage: str) -> Tuple[str, str]:
    """解析 '3～10g' → ('10', '3')"""
    if not dosage:
        return "9", "3"
    m = re.search(r"(\d+(?:\.\d+)?)\s*[～~至到]\s*(\d+(?:\.\d+)?)", dosage)
    if m:
        return m.group(2), m.group(1)  # max, min
    m = re.search(r"(\d+(?:\.\d+)?)\s*g", dosage)
    if m:
        v = m.group(1)
        return v, v
    return "9", "3"


def map_category(cat: str) -> str:
    """分类归一"""
    if not cat:
        return "其他"
    for k, v in CATEGORY_MAP.items():
        if k in cat:
            return v
    return "其他"


def import_herb(bencao_herb: dict, next_id: int) -> dict:
    """本草典单条 → SFW-TCM HERBS 条目"""
    name = bencao_herb.get("name", "").strip()
    if not name:
        return None

    nature, flavor = parse_nature_flavor(bencao_herb.get("properties", ""))
    max_g, min_g = parse_dosage(bencao_herb.get("dosage", ""))
    cls = map_category(bencao_herb.get("category", ""))

    # 归经
    meridian_raw = bencao_herb.get("meridian", "")
    meridians = [m.strip() for m in re.split(r"[，,、]", meridian_raw) if m.strip()] if meridian_raw else []

    # 功效 + 主治
    actions = []
    for a in bencao_herb.get("functions", []):
        if isinstance(a, str) and a.strip():
            actions.append(a.strip())
    for i in bencao_herb.get("indications", []):
        if isinstance(i, str) and i.strip():
            actions.append(i.strip())
    actions = list(dict.fromkeys(actions))[:6]  # 去重, 限 6 条

    # 禁忌
    contra_raw = bencao_herb.get("contraindications", "")
    contra = [c.strip() for c in re.split(r"[，,、;；]", contra_raw) if c.strip()] if contra_raw else []

    # 毒性 / 妊娠 / 配伍禁忌补充
    toxic = 1 if name in KNOWN_TOXIC else 0
    if "有毒" in bencao_herb.get("toxicity", "") or "毒" in bencao_herb.get("properties", ""):
        toxic = 1
    if "反" in contra_raw:
        # 提取 "反XX"
        for m in re.finditer(r"反([^\s,，。；;、]{1,4})", contra_raw):
            contra.append(f"反{m.group(1)}")
    if "畏" in contra_raw:
        for m in re.finditer(r"畏([^\s,，。；;、]{1,4})", contra_raw):
            contra.append(f"畏{m.group(1)}")
    if "忌" in contra_raw or "慎" in contra_raw:
        for m in re.finditer(r"[忌慎]([^\s,，。；;、]{1,4})", contra_raw):
            contra.append(f"{m.group(0)}")

    if name in PREGNANCY_JI:
        pregnancy = "忌"
    elif name in PREGNANCY_SHEN:
        pregnancy = "慎"
    else:
        pregnancy = "可"

    return {
        "id": next_id,
        "name": name,
        "pinyin": bencao_herb.get("pinyin", ""),
        "class": cls,
        "nature": nature,
        "flavor": flavor or "甘",
        "meridians": meridians,
        "actions": actions,
        "contra": contra,
        "toxic": toxic,
        "max_g": max_g,
        "min_g": min_g,
        "pregnancy": pregnancy,
        "source": "本草典 herbs.json (CC BY-SA)",
    }


def dedupe(new_herbs: List[dict], existing_names: Set[str]) -> List[dict]:
    """去重: 正名 + 别名 + 模糊匹配"""
    result = []
    seen = set(existing_names)
    for h in new_herbs:
        name = h["name"]
        # 精确
        if name in seen:
            continue
        # 去常见后缀
        core = name.rstrip("草药材片根炭")
        if core in seen:
            continue
        seen.add(name)
        seen.add(core)
        result.append(h)
    return result


def main():
    if len(sys.argv) < 2:
        print("用法: python import_bencao.py <herbs.json>")
        sys.exit(1)

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"文件不存在: {path}")
        print("先运行: make fetch-bencao")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 支持 {herbs: [...]} 或 [...] 或直接 dict
    if isinstance(data, dict):
        herbs_raw = data.get("herbs", data.get("data", []))
    elif isinstance(data, list):
        herbs_raw = data
    else:
        herbs_raw = [data]

    print(f"📚 本草典原始条目: {len(herbs_raw)}")

    # 加载已有 HERBS 名称
    existing_names = set()
    try:
        from sfw_tcm.engine import HERBS
        existing_names = set(h["name"] for h in HERBS)
    except Exception:
        pass

    # 转换
    new_herbs = []
    next_id = max((h["id"] for h in HERBS), default=50) + 1
    skipped = 0
    for item in herbs_raw:
        if not isinstance(item, dict):
            skipped += 1
            continue
        h = import_herb(item, next_id)
        if h:
            new_herbs.append(h)
            next_id += 1
        else:
            skipped += 1

    # 去重
    unique = dedupe(new_herbs, existing_names)
    print(f"📚 转换后: {len(new_herbs)}, 去重后新增: {len(unique)}, 跳过: {skipped}")

    # 校验
    from collections import Counter
    cls_cnt = Counter(h["class"] for h in unique)
    nature_cnt = Counter(h["nature"] for h in unique)
    toxic = [h["name"] for h in unique if h["toxic"]]
    preg_ji = [h["name"] for h in unique if h["pregnancy"] == "忌"]

    print(f"\n📊 导入统计:")
    print(f"   新增药材: {len(unique)} 味")
    print(f"   功效分类 ({len(cls_cnt)} 类):")
    for c, n in cls_cnt.most_common():
        print(f"     {c:8s} {n:4d} 味")
    print(f"   四气分布:")
    for n, c in nature_cnt.most_common():
        print(f"     {n:6s} {c:4d} 味")
    print(f"   有毒药材: {len(toxic)} 味 → {','.join(toxic[:10])}{'...' if len(toxic)>10 else ''}")
    print(f"   孕妇忌用: {len(preg_ji)} 味 → {','.join(preg_ji[:10])}{'...' if len(preg_ji)>10 else ''}")

    # 输出: 追加到 HERBS
    out_path = "sfw_tcm/engine_bencao.py"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""SFW-TCM 本草典扩展库 (365味, CC BY-SA 4.0)"""\n\n')
        f.write("HERBS_BENCAO = ")
        json.dump(unique, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # 生成合并补丁 (可直接粘贴进 engine.py)
    patch_path = "sfw_tcm/HERBS_bencao_patch.json"
    with open(patch_path, "w", encoding="utf-8") as f:
        json.dump(unique, f, ensure_ascii=False, indent=1)

    # 生成导入报告
    report = {
        "source": "本草典 herbs.json",
        "license": "CC BY-SA 4.0",
        "raw_count": len(herbs_raw),
        "imported": len(unique),
        "skipped": skipped,
        "duplicates_removed": len(new_herbs) - len(unique),
        "classes": dict(cls_cnt),
        "natures": dict(nature_cnt),
        "toxic_count": len(toxic),
        "pregnancy_ji_count": len(preg_ji),
        "total_herbs_after": len(existing_names) + len(unique),
    }
    with open("import_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 输出:")
    print(f"   {out_path}  (独立模块, {len(unique)} 味)")
    print(f"   {patch_path}  (JSON 补丁)")
    print(f"   import_report.json")
    print(f"\n📈 库规模: {len(existing_names)} → {report['total_herbs_after']} 味 (+{len(unique)})")
    print(f"\n下一步:")
    print(f"   1. 审核 HERBS_bencao_patch.json (重点: 用量/妊娠/毒性)")
    print(f"   2. 合并进 sfw_tcm/engine.py HERBS")
    print(f"   3. 补充方剂库 (本草典 formulas.json 112 首)")
    print(f"   4. 重跑 benchmarks/tcm_tasks.py 验证覆盖率提升")


if __name__ == "__main__":
    main()
