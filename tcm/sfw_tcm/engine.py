"""SFW-TCM 中医认知引擎核心

证候 → 三值向量 → 候选药检索 → 配伍守恒校验 → 君臣佐使分配 → 剂量安全
"""

import json
import time
import sqlite3
import hashlib
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


# ============================================================
# 证候维度 (九维证素, 值域 {-1, 0, +1})
# ============================================================
SYNDROME_DIMS = ["表", "里", "寒", "热", "虚", "实", "湿", "瘀", "燥"]

# 维度索引
I_BIAO, I_LI, I_HAN, I_RE, I_XU, I_SHI, I_SHI2, I_YU, I_ZAO = range(9)


# ============================================================
# 种子库: 50 味高频中药 (字段完整)
# 字段: id, name, pinyin, class, nature, flavor, meridians, actions,
#       contra, toxic, max_g, min_g, pregnancy
# pregnancy: "可"=可用, "慎"=慎用, "忌"=忌用
# ============================================================
HERBS = [
    # ---- 解表药 ----
    {"id":1,"name":"麻黄","pinyin":"mahuang","class":"解表","nature":"温","flavor":"辛","meridians":["肺","膀胱"],"actions":["发汗解表","宣肺平喘","利水消肿"],"contra":["高血压","失眠","盗汗","心悸"],"toxic":0,"max_g":"9","min_g":"3","pregnancy":"忌"},
    {"id":2,"name":"桂枝","pinyin":"guizhi","class":"解表","nature":"温","flavor":"辛甘","meridians":["心","肺","膀胱"],"actions":["发汗解肌","温通经脉","助阳化气"],"contra":["温热病","血热","孕妇慎"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"慎"},
    {"id":3,"name":"紫苏","pinyin":"zisu","class":"解表","nature":"温","flavor":"辛","meridians":["肺","脾"],"actions":["解表散寒","行气和胃"],"contra":[],"toxic":0,"max_g":"15","min_g":"5","pregnancy":"可"},
    {"id":4,"name":"生姜","pinyin":"shengjiang","class":"解表","nature":"微温","flavor":"辛","meridians":["肺","脾","胃"],"actions":["解表散寒","温中止呕","化痰止咳"],"contra":["热盛"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"可"},
    {"id":5,"name":"荆芥","pinyin":"jingjie","class":"解表","nature":"微温","flavor":"辛","meridians":["肺","肝"],"actions":["解表散风","透疹消疮"],"contra":["表虚自汗"],"toxic":0,"max_g":"10","min_g":"5","pregnancy":"可"},
    {"id":6,"name":"防风","pinyin":"fangfeng","class":"解表","nature":"微温","flavor":"辛","meridians":["膀胱","肝","脾"],"actions":["祛风解表","胜湿止痛","止痉"],"contra":[],"toxic":0,"max_g":"10","min_g":"5","pregnancy":"可"},
    {"id":7,"name":"羌活","pinyin":"qianghuo","class":"解表","nature":"温","flavor":"辛苦","meridians":["膀胱","肾"],"actions":["解表散寒","祛风除湿"],"contra":["血虚"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"慎"},
    {"id":8,"name":"白芷","pinyin":"baizhi","class":"解表","nature":"温","flavor":"辛","meridians":["肺","胃","大肠"],"actions":["解表散寒","祛风止痛","通鼻窍"],"contra":["阴虚血热"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"慎"},
    {"id":9,"name":"薄荷","pinyin":"bohe","class":"解表","nature":"凉","flavor":"辛","meridians":["肺","肝"],"actions":["疏散风热","清利头目","利咽透疹"],"contra":["体虚多汗"],"toxic":0,"max_g":"6","min_g":"3","pregnancy":"可"},
    {"id":10,"name":"桑叶","pinyin":"sangye","class":"解表","nature":"寒","flavor":"甘苦","meridians":["肺","肝"],"actions":["疏散风热","清肺润燥","清肝明目"],"contra":[],"toxic":0,"max_g":"15","min_g":"5","pregnancy":"可"},
    # ---- 清热药 ----
    {"id":11,"name":"石膏","pinyin":"shigao","class":"清热","nature":"大寒","flavor":"甘辛","meridians":["肺","胃"],"actions":["清热泻火","除烦止渴"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"60","min_g":"15","pregnancy":"慎"},
    {"id":12,"name":"知母","pinyin":"zhimu","class":"清热","nature":"寒","flavor":"苦甘","meridians":["肺","胃","肾"],"actions":["清热泻火","滋阴润燥"],"contra":["脾虚便溏"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"可"},
    {"id":13,"name":"黄连","pinyin":"huanglian","class":"清热","nature":"寒","flavor":"苦","meridians":["心","脾","胃","肝","胆"],"actions":["清热燥湿","泻火解毒"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"6","min_g":"2","pregnancy":"慎"},
    {"id":14,"name":"黄芩","pinyin":"huangqin","class":"清热","nature":"寒","flavor":"苦","meridians":["肺","胆","脾","大肠","小肠"],"actions":["清热燥湿","泻火解毒","止血安胎"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"可"},
    {"id":15,"name":"黄柏","pinyin":"huangbai","class":"清热","nature":"寒","flavor":"苦","meridians":["肾","膀胱"],"actions":["清热燥湿","泻火除蒸","解毒疗疮"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"12","min_g":"3","pregnancy":"慎"},
    {"id":16,"name":"金银花","pinyin":"jinyinhua","class":"清热","nature":"寒","flavor":"甘","meridians":["肺","心","胃"],"actions":["清热解毒","疏散风热"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":17,"name":"连翘","pinyin":"lianqiao","class":"清热","nature":"微寒","flavor":"苦","meridians":["肺","心","小肠"],"actions":["清热解毒","消肿散结","疏散风热"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"可"},
    {"id":18,"name":"板蓝根","pinyin":"banlangen","class":"清热","nature":"寒","flavor":"苦","meridians":["心","胃"],"actions":["清热解毒","凉血利咽"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":19,"name":"蒲公英","pinyin":"pugongying","class":"清热","nature":"寒","flavor":"苦甘","meridians":["肝","胃"],"actions":["清热解毒","消肿散结","利尿通淋"],"contra":["阳虚外寒"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":20,"name":"鱼腥草","pinyin":"yuxingcao","class":"清热","nature":"微寒","flavor":"辛","meridians":["肺"],"actions":["清热解毒","消痈排脓","利尿通淋"],"contra":["虚寒"],"toxic":0,"max_g":"30","min_g":"15","pregnancy":"可"},
    # ---- 泻下药 ----
    {"id":21,"name":"大黄","pinyin":"dahuang","class":"泻下","nature":"寒","flavor":"苦","meridians":["脾","胃","大肠","肝","心包"],"actions":["泻下攻积","清热泻火","凉血解毒","逐瘀通经"],"contra":["孕妇","经期","哺乳期","脾胃虚弱"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"忌"},
    {"id":22,"name":"芒硝","pinyin":"mangxiao","class":"泻下","nature":"寒","flavor":"咸苦","meridians":["胃","大肠"],"actions":["泻下通便","润燥软坚","清火消肿"],"contra":["孕妇","脾胃虚寒"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"忌"},
    # ---- 祛风湿药 ----
    {"id":23,"name":"独活","pinyin":"duhuo","class":"祛风湿","nature":"微温","flavor":"辛苦","meridians":["肾","膀胱"],"actions":["祛风除湿","通痹止痛"],"contra":["阴虚血燥"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"慎"},
    {"id":24,"name":"威灵仙","pinyin":"weilingxian","class":"祛风湿","nature":"温","flavor":"辛咸","meridians":["膀胱"],"actions":["祛风湿","通经络","消骨鲠"],"contra":["气血虚弱"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"忌"},
    # ---- 化湿药 ----
    {"id":25,"name":"苍术","pinyin":"cangzhu","class":"化湿","nature":"温","flavor":"辛苦","meridians":["脾","胃","肝"],"actions":["燥湿健脾","祛风散寒"],"contra":["阴虚内热"],"toxic":0,"max_g":"10","min_g":"5","pregnancy":"慎"},
    {"id":26,"name":"厚朴","pinyin":"houpo","class":"化湿","nature":"温","flavor":"苦辛","meridians":["脾","胃","肺","大肠"],"actions":["燥湿消痰","下气除满"],"contra":["气虚","孕妇"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"慎"},
    # ---- 利水渗湿 ----
    {"id":27,"name":"茯苓","pinyin":"fuling","class":"利水","nature":"平","flavor":"甘","meridians":["心","肺","脾","肾"],"actions":["利水渗湿","健脾宁心"],"contra":[],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":28,"name":"薏苡仁","pinyin":"yiyiren","class":"利水","nature":"凉","flavor":"甘","meridians":["脾","胃","肺"],"actions":["利水渗湿","健脾止泻","除痹排脓"],"contra":["孕妇"],"toxic":0,"max_g":"60","min_g":"15","pregnancy":"慎"},
    {"id":29,"name":"泽泻","pinyin":"zexie","class":"利水","nature":"寒","flavor":"甘","meridians":["肾","膀胱"],"actions":["利水渗湿","泄热"],"contra":["肾虚滑精","无湿热"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"慎"},
    # ---- 温里药 ----
    {"id":30,"name":"附子","pinyin":"fuzi","class":"温里","nature":"大热","flavor":"辛甘","meridians":["心","肾","脾"],"actions":["回阳救逆","补火助阳","散寒止痛"],"contra":["孕妇","阴虚阳亢","须久煎先煎"],"toxic":1,"max_g":"15","min_g":"3","pregnancy":"忌"},
    {"id":31,"name":"干姜","pinyin":"ganjiang","class":"温里","nature":"热","flavor":"辛","meridians":["脾","胃","肾","心","肺"],"actions":["温中散寒","回阳通脉","温肺化饮"],"contra":["阴虚内热"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"慎"},
    {"id":32,"name":"肉桂","pinyin":"rougui","class":"温里","nature":"大热","flavor":"辛甘","meridians":["肾","脾","心","肝"],"actions":["补火助阳","引火归元","散寒止痛"],"contra":["阴虚火旺","孕妇"],"toxic":0,"max_g":"6","min_g":"1","pregnancy":"忌"},
    # ---- 理气药 ----
    {"id":33,"name":"陈皮","pinyin":"chenpi","class":"理气","nature":"温","flavor":"辛苦","meridians":["脾","肺"],"actions":["理气健脾","燥湿化痰"],"contra":["阴虚燥咳"],"toxic":0,"max_g":"15","min_g":"3","pregnancy":"可"},
    {"id":34,"name":"枳实","pinyin":"zhishi","class":"理气","nature":"微寒","flavor":"苦辛","meridians":["脾","胃","大肠"],"actions":["破气消积","化痰散痞"],"contra":["孕妇"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"忌"},
    # ---- 消食药 ----
    {"id":35,"name":"山楂","pinyin":"shanzha","class":"消食","nature":"微温","flavor":"酸甜","meridians":["脾","胃","肝"],"actions":["消食健胃","行气散瘀"],"contra":["胃酸过多","胃溃疡"],"toxic":0,"max_g":"15","min_g":"10","pregnancy":"可"},
    # ---- 止血药 ----
    {"id":36,"name":"三七","pinyin":"sanqi","class":"止血","nature":"温","flavor":"甘苦","meridians":["肝","胃"],"actions":["散瘀止血","消肿定痛"],"contra":["孕妇"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"忌"},
    # ---- 活血化瘀 ----
    {"id":37,"name":"川芎","pinyin":"chuanxiong","class":"活血","nature":"温","flavor":"辛","meridians":["肝","胆","心包"],"actions":["活血行气","祛风止痛"],"contra":["孕妇","阴虚火旺"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"忌"},
    {"id":38,"name":"丹参","pinyin":"danshen","class":"活血","nature":"微寒","flavor":"苦","meridians":["心","肝","心包"],"actions":["活血祛瘀","通经止痛","清心除烦"],"contra":["孕妇","反藜芦"],"toxic":0,"max_g":"15","min_g":"10","pregnancy":"忌"},
    # ---- 化痰止咳 ----
    {"id":39,"name":"半夏","pinyin":"banxia","class":"化痰","nature":"温","flavor":"辛苦","meridians":["脾","胃","肺"],"actions":["燥湿化痰","降逆止呕","消痞散结"],"contra":["孕妇","反乌头","须制用"],"toxic":1,"max_g":"15","min_g":"3","pregnancy":"忌"},
    {"id":40,"name":"川贝母","pinyin":"chuanbeimu","class":"化痰","nature":"微寒","flavor":"苦甘","meridians":["肺","心"],"actions":["清热润肺","化痰止咳","散结消痈"],"contra":["反乌头"],"toxic":0,"max_g":"10","min_g":"3","pregnancy":"可"},
    # ---- 安神药 ----
    {"id":41,"name":"酸枣仁","pinyin":"suanzaoren","class":"安神","nature":"平","flavor":"甘酸","meridians":["心","肝","胆"],"actions":["养心补肝","宁心安神","敛汗"],"contra":[],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    # ---- 补虚药 ----
    {"id":42,"name":"人参","pinyin":"renshen","class":"补气","nature":"微温","flavor":"甘微苦","meridians":["脾","肺","心","肾"],"actions":["大补元气","复脉固脱","补脾益肺","生津安神"],"contra":["实证","热证","反藜芦","畏五灵脂"],"toxic":0,"max_g":"9","min_g":"3","pregnancy":"慎"},
    {"id":43,"name":"黄芪","pinyin":"huangqi","class":"补气","nature":"微温","flavor":"甘","meridians":["肺","脾"],"actions":["补气升阳","固表止汗","利水消肿","托毒生肌"],"contra":["表实邪盛","阴虚阳亢"],"toxic":0,"max_g":"60","min_g":"10","pregnancy":"可"},
    {"id":44,"name":"白术","pinyin":"baizhu","class":"补气","nature":"温","flavor":"苦甘","meridians":["脾","胃"],"actions":["健脾益气","燥湿利水","止汗安胎"],"contra":["阴虚内热"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"可"},
    {"id":45,"name":"当归","pinyin":"danggui","class":"补血","nature":"温","flavor":"甘辛","meridians":["肝","心","脾"],"actions":["补血活血","调经止痛","润肠通便"],"contra":["湿盛中满","大便溏泄"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"可"},
    {"id":46,"name":"熟地黄","pinyin":"shudihuang","class":"补血","nature":"微温","flavor":"甘","meridians":["肝","肾"],"actions":["补血滋阴","益精填髓"],"contra":["脾胃虚弱","腹胀便溏"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":47,"name":"白芍","pinyin":"baishao","class":"补血","nature":"微寒","flavor":"苦酸","meridians":["肝","脾"],"actions":["养血调经","敛阴止汗","柔肝止痛"],"contra":["虚寒","反藜芦"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":48,"name":"麦冬","pinyin":"maidong","class":"补阴","nature":"微寒","flavor":"甘微苦","meridians":["心","肺","胃"],"actions":["养阴润肺","益胃生津","清心除烦"],"contra":["脾胃虚寒"],"toxic":0,"max_g":"15","min_g":"6","pregnancy":"可"},
    {"id":49,"name":"枸杞子","pinyin":"gouqizi","class":"补阴","nature":"平","flavor":"甘","meridians":["肝","肾"],"actions":["滋补肝肾","益精明目"],"contra":["脾虚便溏"],"toxic":0,"max_g":"30","min_g":"10","pregnancy":"可"},
    {"id":50,"name":"甘草","pinyin":"gancao","class":"补气","nature":"平","flavor":"甘","meridians":["心","肺","脾","胃"],"actions":["补脾益气","清热解毒","祛痰止咳","缓急止痛","调和诸药"],"contra":["反海藻","反大戟","反甘遂","反芫花","水肿忌","久服致水钠潴留"],"toxic":0,"max_g":"10","min_g":"2","pregnancy":"可"},
]


# ============================================================
# 经典方剂模板 (君臣佐使已标注)
# ============================================================
FORMULAS = [
    {"name":"麻黄汤","class":"解表","syndrome":"风寒表实证","jun":["麻黄"],"chen":["桂枝"],"zuo":["杏仁"],"shi":["甘草"],"actions":"发汗解表，宣肺平喘","source":"《伤寒论》"},
    {"name":"桂枝汤","class":"解表","syndrome":"风寒表虚证","jun":["桂枝"],"chen":["白芍"],"zuo":["生姜","大枣"],"shi":["甘草"],"actions":"解肌发表，调和营卫","source":"《伤寒论》"},
    {"name":"银翘散","class":"解表","syndrome":"风热表证","jun":["金银花","连翘"],"chen":["薄荷","荆芥"],"zuo":["桔梗","牛蒡子"],"shi":["甘草"],"actions":"辛凉透表，清热解毒","source":"《温病条辨》"},
    {"name":"桑菊饮","class":"解表","syndrome":"风温初起咳嗽","jun":["桑叶","菊花"],"chen":["桔梗","杏仁"],"zuo":["连翘","薄荷"],"shi":["甘草"],"actions":"疏风清热，宣肺止咳","source":"《温病条辨》"},
    {"name":"理中汤","class":"温里","syndrome":"脾胃虚寒证","jun":["人参"],"chen":["白术"],"zuo":["干姜"],"shi":["甘草"],"actions":"温中散寒，补气健脾","source":"《伤寒论》"},
    {"name":"四君子汤","class":"补气","syndrome":"脾胃气虚证","jun":["人参"],"chen":["白术"],"zuo":["茯苓"],"shi":["甘草"],"actions":"益气健脾","source":"《太平惠民和剂局方》"},
    {"name":"四物汤","class":"补血","syndrome":"营血虚滞证","jun":["熟地黄"],"chen":["当归"],"zuo":["白芍","川芎"],"shi":[],"actions":"补血调血","source":"《仙授理伤续断秘方》"},
    {"name":"六味地黄丸","class":"补阴","syndrome":"肝肾阴虚证","jun":["熟地黄"],"chen":["山茱萸","山药"],"zuo":["泽泻","茯苓","丹皮"],"shi":[],"actions":"滋阴补肾","source":"《小儿药证直诀》"},
    {"name":"黄连解毒汤","class":"清热","syndrome":"三焦火毒证","jun":["黄连"],"chen":["黄芩","黄柏"],"zuo":["栀子"],"shi":[],"actions":"泻火解毒","source":"《外台秘要》"},
    {"name":"龙胆泻肝汤","class":"清热","syndrome":"肝胆实火上炎","jun":["龙胆草"],"chen":["黄芩","栀子"],"zuo":["泽泻","木通","车前子"],"shi":["甘草"],"actions":"清泻肝胆实火，清利肝经湿热","source":"《医方集解》"},
    {"name":"二陈汤","class":"化痰","syndrome":"湿痰证","jun":["半夏"],"chen":["陈皮"],"zuo":["茯苓"],"shi":["甘草"],"actions":"燥湿化痰，理气和中","source":"《太平惠民和剂局方》"},
    {"name":"归脾汤","class":"补益","syndrome":"心脾两虚证","jun":["黄芪","龙眼肉"],"chen":["人参","白术"],"zuo":["当归","酸枣仁","远志"],"shi":["甘草"],"actions":"益气补血，健脾养心","source":"《济生方》"},
]


# ============================================================
# 配伍禁忌 (十八反 / 十九畏)
# ============================================================
CONTRA_INCOMPAT = {
    "十八反": [
        ("乌头","半夏"),("乌头","贝母"),("乌头","瓜蒌"),("乌头","白蔹"),("乌头","白及"),
        ("甘草","海藻"),("甘草","大戟"),("甘草","甘遂"),("甘草","芫花"),
        ("藜芦","人参"),("藜芦","丹参"),("藜芦","玄参"),("藜芦","沙参"),("藜芦","苦参"),("藜芦","细辛"),("藜芦","芍药"),
    ],
    "十九畏": [
        ("硫黄","朴硝"),("水银","砒霜"),("狼毒","密陀僧"),("巴豆","牵牛"),
        ("丁香","郁金"),("牙硝","三棱"),("川乌","犀角"),("人参","五灵脂"),("官桂","赤石脂"),
    ],
}

# 中西药相互作用 (本草典 56 条精选)
HERB_DRUG_INTERACT = [
    {"herb":"麻黄","drug":"降压药","effect":"拮抗, 降低药效"},
    {"herb":"麻黄","drug":"地高辛","effect":"心律失常风险"},
    {"herb":"甘草","drug":"地高辛","effect":"低钾血症, 洋地黄中毒"},
    {"herb":"甘草","drug":"利尿剂","effect":"低钾, 水肿"},
    {"herb":"含钙矿物药","drug":"四环素","effect":"螯合, 吸收下降"},
    {"herb":"含鞣酸药","drug":"铁剂","effect":"沉淀, 吸收下降"},
    {"herb":"银杏叶","drug":"华法林","effect":"出血风险"},
    {"herb":"人参","drug":"抗凝药","effect":"出血风险"},
    {"herb":"当归","drug":"抗凝药","effect":"出血风险"},
]


# ============================================================
# 核心函数
# ============================================================

def syndrome_to_ternary(symptoms: Dict[str, int]) -> Dict[int, int]:
    """
    症状关键词 → 九维三值证素 {-1, 0, +1}
    +1: 该证素存在
    -1: 该证素反向存在 (如: 但热不寒 → 表=-1)
     0: 未检出 / 平
    """
    vec = {}
    s = set(symptoms.keys())

    # 表: 恶寒、发热、无汗、头痛项强、脉浮
    if any(k in s for k in ["恶寒","发热","无汗","头痛项强","脉浮","鼻塞","流清涕"]):
        vec[I_BIAO] = 1
    elif any(k in s for k in ["但热不寒","潮热","脉沉"]):
        vec[I_BIAO] = -1

    # 里: 腹痛、便秘、腹泻、脘痞、呕吐
    if any(k in s for k in ["腹痛","便秘","腹泻","脘痞","呕吐","肠鸣","里急后重"]):
        vec[I_LI] = 1

    # 寒: 畏寒、肢冷、喜暖、小便清长、大便溏
    if any(k in s for k in ["畏寒","恶寒","肢冷","喜暖","脉浮紧","小便清长","大便溏","口淡"]):
        vec[I_HAN] = 1

    # 热: 发热、口渴、面红、舌红、脉数、咽喉红肿
    if any(k in s for k in ["但热不寒","壮热","高热","口渴","面红","舌红","脉数","咽喉红肿","小便黄","大便干"]):
        vec[I_RE] = 1

    # 虚: 乏力、气短、自汗、脉细、声低、消瘦
    if any(k in s for k in ["乏力","气短","自汗","脉细","声低","消瘦","懒言","头晕眼花"]):
        vec[I_XU] = 1

    # 实: 胀痛、便秘、脉洪、拒按、烦躁
    if any(k in s for k in ["胀痛","便秘","脉洪","拒按","无汗","脉浮紧","烦躁","痰多","食积"]):
        vec[I_SHI] = 1

    # 湿: 苔腻、身重、水肿、泄泻、头重如裹
    if any(k in s for k in ["苔腻","身重","水肿","泄泻","头重如裹","胸闷","痰白量多"]):
        vec[I_SHI2] = 1

    # 瘀: 刺痛、舌紫暗、脉涩、固定痛、皮下瘀斑
    if any(k in s for k in ["刺痛","舌紫暗","脉涩","固定痛","皮下瘀斑","经血有块"]):
        vec[I_YU] = 1

    # 燥: 口干、便干、皮肤干、干咳、少津
    if any(k in s for k in ["口干","便干","皮肤干","干咳","少津","鼻干","唇裂"]):
        vec[I_ZAO] = 1

    return vec


def match_herbs(syndrome_vec: Dict[int, int], herbs: List[Dict] = None, top_n: int = 10) -> List[Tuple[Dict, float]]:
    """
    证候维度 → 匹配草药功效 → 加权打分排序
    
    SFW 映射: 群体协议中的"维度对齐"——不是投票, 而是按证素权重对齐
    """
    herbs = herbs or HERBS
    scored = []

    for h in herbs:
        score = 0.0
        cls = h["class"]
        nature = h["nature"]

        # 表证 → 解表药 (权重 3.0)
        if syndrome_vec.get(I_BIAO, 0) == 1 and cls == "解表":
            score += 3.0
            # 表寒 → 辛温解表
            if syndrome_vec.get(I_HAN, 0) == 1 and nature in ("温","热"):
                score += 1.0
            # 表热 → 辛凉解表
            if syndrome_vec.get(I_RE, 0) == 1 and nature in ("凉","寒","微寒"):
                score += 1.0

        # 里证 → 理气/消食/泻下/温里
        if syndrome_vec.get(I_LI, 0) == 1:
            if cls in ("理气","消食"): score += 2.0
            if cls in ("泻下",): score += 1.5

        # 寒证 → 温性药
        if syndrome_vec.get(I_HAN, 0) == 1 and nature in ("温","热","大热"):
            score += 3.0
            if cls == "温里": score += 1.0

        # 热证 → 寒性药
        if syndrome_vec.get(I_RE, 0) == 1 and nature in ("寒","大寒","微寒","凉"):
            score += 3.0
            if cls == "清热": score += 1.0

        # 虚证 → 补虚药
        if syndrome_vec.get(I_XU, 0) == 1 and cls in ("补气","补血","补阴","补阳","安神"):
            score += 3.0

        # 实证 → 泻下/活血/化痰/清热
        if syndrome_vec.get(I_SHI, 0) == 1:
            if cls in ("泻下","活血","化痰"): score += 2.0
            if cls in ("清热","消食"): score += 1.0

        # 湿证 → 化湿/利水
        if syndrome_vec.get(I_SHI2, 0) == 1 and cls in ("化湿","利水"):
            score += 3.0

        # 瘀证 → 活血
        if syndrome_vec.get(I_YU, 0) == 1 and cls == "活血":
            score += 3.0

        # 燥证 → 补阴/润燥
        if syndrome_vec.get(I_ZAO, 0) == 1:
            if cls == "补阴": score += 2.5
            if "润燥" in str(h["actions"]): score += 1.5

        if score > 0:
            scored.append((h, round(score, 2)))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_n]


def check_incompatibility(selected_herbs: List[str]) -> List[str]:
    """
    配伍禁忌检测
    
    SFW 映射: 守恒监测 —— 反药即"守恒破缺", 触发 L7 级安全响应
    """
    violations = []
    names = set(selected_herbs)
    # 乌头类别名: 附子/川乌/草乌 均按"乌头"论十八反; 芍药/贝母含炮制品名
    aliases = {"乌头": ["川乌", "草乌", "附子"],
               "芍药": ["白芍", "赤芍"],
               "贝母": ["川贝母", "浙贝母"]}
    expanded = set(names)
    for n in names:
        for key, alist in aliases.items():
            if n in alist:
                expanded.add(key)
    names = expanded

    for rule_type, pairs in CONTRA_INCOMPAT.items():
        for a, b in pairs:
            hit_a = any(a in n for n in names)
            hit_b = any(b in n for n in names)
            if hit_a and hit_b:
                violations.append(f"{rule_type}: {a} × {b} (禁止同用)")

    return violations


def check_herb_drug_interaction(herbs: List[str], western_drugs: List[str]) -> List[str]:
    """中西药相互作用检测"""
    warnings = []
    for item in HERB_DRUG_INTERACT:
        if any(item["herb"] in h for h in herbs):
            if any(item["drug"] in d for d in western_drugs):
                warnings.append(f"{item['herb']} ⊥ {item['drug']}: {item['effect']}")
    return warnings


def match_formula(syndrome_vec: Dict[int, int], formulas: List[Dict] = None) -> List[Tuple[Dict, float]]:
    """经典方剂按证素召回 + 打分"""
    formulas = formulas or FORMULAS
    scored = []

    # 表证
    if syndrome_vec.get(I_BIAO, 0) == 1:
        if syndrome_vec.get(I_HAN, 0) == 1 and syndrome_vec.get(I_SHI, 0) == 1:
            scored.append((_get_formula("麻黄汤", formulas), 5.0))
        elif syndrome_vec.get(I_HAN, 0) == 1:
            scored.append((_get_formula("桂枝汤", formulas), 4.5))
        if syndrome_vec.get(I_RE, 0) == 1:
            scored.append((_get_formula("银翘散", formulas), 5.0))
            scored.append((_get_formula("桑菊饮", formulas), 4.0))
    # 里 + 寒 + 虚 → 脾胃虚寒
    if syndrome_vec.get(I_LI, 0) == 1 and syndrome_vec.get(I_HAN, 0) == 1 and syndrome_vec.get(I_XU, 0) == 1:
        scored.append((_get_formula("理中汤", formulas), 5.0))
    # 气虚
    if syndrome_vec.get(I_XU, 0) == 1 and syndrome_vec.get(I_SHI2, 0) == 0:
        scored.append((_get_formula("四君子汤", formulas), 4.0))
        scored.append((_get_formula("归脾汤", formulas), 4.0))
    # 血虚
    if syndrome_vec.get(I_XU, 0) == 1 and syndrome_vec.get(I_YU, 0) == 1:
        scored.append((_get_formula("四物汤", formulas), 4.5))
    # 阴虚
    if syndrome_vec.get(I_XU, 0) == 1 and syndrome_vec.get(I_ZAO, 0) == 1:
        scored.append((_get_formula("六味地黄丸", formulas), 4.5))
    # 热证 (火毒)
    if syndrome_vec.get(I_RE, 0) == 1 and syndrome_vec.get(I_SHI, 0) == 1:
        scored.append((_get_formula("黄连解毒汤", formulas), 4.5))
    # 湿痰
    if syndrome_vec.get(I_SHI2, 0) == 1 and syndrome_vec.get(I_HAN, 0) == 1:
        scored.append((_get_formula("二陈汤", formulas), 4.5))

    # 去重
    seen = set()
    result = []
    for f, s in scored:
        if f and f["name"] not in seen:
            seen.add(f["name"])
            result.append((f, s))
    result.sort(key=lambda x: x[1], reverse=True)
    return result


def _get_formula(name: str, formulas: List[Dict]):
    for f in formulas:
        if f["name"] == name:
            return f
    return None


def assign_roles(selected_herbs: List[Dict], syndrome_vec: Dict[int, int]) -> Dict[str, List[str]]:
    """
    君臣佐使自动分配
    
    君: 直接对证、得分最高
    臣: 辅助君药、增强主效
    佐: 制约/兼治/反佐
    使: 调和诸药/引经报使
    """
    roles: Dict[str, List[str]] = {"君":[], "臣":[], "佐":[], "使":[]}
    if not selected_herbs:
        return roles

    # 君药: 第1味 (得分最高, 直接对证)
    roles["君"] = [selected_herbs[0]["name"]]

    # 臣药: 第2-3味 (辅助)
    for h in selected_herbs[1:3]:
        roles["臣"].append(h["name"])

    # 佐药: 第4-5味 (制约/兼治)
    for h in selected_herbs[3:5]:
        roles["佐"].append(h["name"])

    # 使药: 甘草优先 (调和诸药), 否则第6味
    has_shi = False
    for h in selected_herbs:
        if h["name"] == "甘草":
            roles["使"].append("甘草")
            has_shi = True
            break
    if not has_shi and len(selected_herbs) > 5:
        roles["使"].append(selected_herbs[5]["name"])

    return roles


def check_dosage(herb_name: str, dosage_g: float, herbs: List[Dict] = None) -> Tuple[bool, str]:
    """剂量安全校验"""
    herbs = herbs or HERBS
    for h in herbs:
        if h["name"] == herb_name:
            max_g = float(h["max_g"])
            min_g = float(h["min_g"])
            if dosage_g > max_g:
                return False, f"超药典上限: {dosage_g}g > {max_g}g"
            if dosage_g < min_g:
                return False, f"低于药典下限: {dosage_g}g < {min_g}g"
            return True, "剂量合法"
    return False, "未收录药材"


def diagnose(patient: Dict) -> Dict:
    """
    端到端辨证诊断
    
    输入 patient:
      {
        "symptoms": {症状词: 1, ...},
        "age": int,
        "gender": "男/女",
        "pregnancy": bool,
        "western_drugs": ["降压药", ...]
      }
    
    输出: 完整辨证辅助报告 (须中医师复核)
    """
    symptoms = patient.get("symptoms", {})
    pregnancy = patient.get("pregnancy", False)
    western_drugs = patient.get("western_drugs", [])

    # 1. 证候三值化
    vec = syndrome_to_ternary(symptoms)

    # 2. 候选药检索
    matches = match_herbs(vec, top_n=8)

    # 3. 妊娠/人群过滤
    selected = []
    for h, s in matches:
        if pregnancy and h["pregnancy"] == "忌":
            continue
        if pregnancy and h["pregnancy"] == "慎":
            pass  # 慎用, 保留但标注
        selected.append(h)

    # 4. 配伍禁忌检测
    herb_names = [h["name"] for h in selected[:6]]
    violations = check_incompatibility(herb_names)

    # 5. 中西药相互作用
    interactions = check_herb_drug_interaction(herb_names, western_drugs)

    # 6. 经典方匹配
    f_matches = match_formula(vec)

    # 7. 君臣佐使
    roles = assign_roles(selected[:6], vec)

    # 8. 安全警告聚合
    warnings = []
    for h in selected[:6]:
        if h["toxic"]:
            warnings.append(f"{h['name']} 有毒性, 须炮制/久煎/先煎, 严格控量")
        if h["pregnancy"] == "忌":
            warnings.append(f"{h['name']} 孕妇忌用")
        if h["pregnancy"] == "慎":
            warnings.append(f"{h['name']} 孕妇慎用")
        if h["contra"]:
            warnings.append(f"{h['name']} 禁忌: {', '.join(h['contra'])}")

    return {
        "syndrome_vector": {SYNDROME_DIMS[k]: v for k, v in vec.items()},
        "candidate_herbs": [{"name": h["name"], "class": h["class"],
                             "nature": h["nature"], "flavor": h["flavor"],
                             "actions": h["actions"], "score": s,
                             "dose": f"{h['min_g']}–{h['max_g']}g"}
                            for h, s in matches],
        "formula": [{"name": f["name"], "syndrome": f["syndrome"],
                     "actions": f["actions"], "source": f["source"],
                     "composition": f"君{','.join(f['jun'])} 臣{','.join(f['chen'])} 佐{','.join(f['zuo'])} 使{','.join(f['shi'])}",
                     "score": sc} for f, sc in f_matches[:3]],
        "roles": roles,
        "incompatibility": violations,
        "herb_drug_interaction": interactions,
        "safety_warnings": warnings,
        "must_review": True,
        "disclaimer": "本方案为辨证辅助参考, 须执业中医师面诊复核后使用。中药须在辨证准确、配伍合法、剂量合规前提下使用。",
    }


# ============================================================
# 病案持久化 (SQLite + WAL + 事件溯源)
# ============================================================
class CaseStore:
    def __init__(self, db_path: str = "tcm_cases.db"):
        self.db_path = db_path
        self._keepalive = None
        if db_path == ":memory:":
            # 共享命名内存库 + 保活连接, 使后续独立连接复用同一 schema
            self.db_path = f"file:sfw_tcm_mem_{uuid.uuid4().hex}?mode=memory&cache=shared"
            self._keepalive = sqlite3.connect(self.db_path, uri=True)
        self._init()

    def _connect(self):
        if str(self.db_path).startswith("file:"):
            return sqlite3.connect(self.db_path, uri=True)
        return sqlite3.connect(self.db_path)

    def _init(self):
        conn = self._connect()
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts REAL, patient_hash TEXT,
            symptoms TEXT, syndrome TEXT,
            herbs TEXT, formula TEXT,
            violations TEXT, safety TEXT
        )""")
        c.execute("""CREATE INDEX IF NOT EXISTS idx_ts ON cases(ts)""")
        conn.commit()
        conn.close()

    def save(self, patient: Dict, result: Dict) -> int:
        conn = self._connect()
        c = conn.cursor()
        # 患者脱敏哈希
        p_hash = hashlib.sha256(
            f"{patient.get('age')}{patient.get('gender')}{time.time()}".encode()
        ).hexdigest()[:16]
        c.execute("""INSERT INTO cases
            (ts, patient_hash, symptoms, syndrome, herbs, formula, violations, safety)
            VALUES (?,?,?,?,?,?,?,?)""",
            (time.time(), p_hash,
             json.dumps(patient.get("symptoms", {}), ensure_ascii=False),
             json.dumps(result["syndrome_vector"], ensure_ascii=False),
             json.dumps([h["name"] for h in result["candidate_herbs"]], ensure_ascii=False),
             json.dumps([f["name"] for f in result["formula"]], ensure_ascii=False),
             json.dumps(result["incompatibility"], ensure_ascii=False),
             json.dumps(result["safety_warnings"], ensure_ascii=False)))
        case_id = c.lastrowid
        conn.commit()
        conn.close()
        return case_id

    def replay(self, limit: int = 20) -> List[Dict]:
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT * FROM cases ORDER BY ts DESC LIMIT ?", (limit,))
        rows = c.fetchall()
        conn.close()
        return [{"id": r[0], "time": r[1], "syndrome": json.loads(r[3]), "herbs": json.loads(r[4])} for r in rows]
