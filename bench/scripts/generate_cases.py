#!/usr/bin/env python3
"""Generate 12 logically tight mystery cases split into train (6), test (3), guardrail (3).

Design principles:
- Every culprit (or non-crime accident in guardrail) is provable by concrete evidence contradictions.
- Hidden evidence must be discovered via search_scene and/or verified via forensic_check.
- Suspects have realistic alibis, red herrings, and pressure/crack triggers when confronted with
  contradicting evidence.
- Ground truth is stored in a separate file (bench/ground_truth.json) so the runtime agent package
  never has access to answers.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "cases"
CASES_DIR.mkdir(parents=True, exist_ok=True)


CASES = [
    # ===================== TRAIN (6 cases) =====================
    {
        "case_id": "case-001",
        "split": "train",
        "title": "星尘钟表行失窃案",
        "difficulty": "standard",
        "category": "alibi_time_tampering",
        "setting": "老城区星尘古董钟表行",
        "incident_time": "2026-11-08 21:30–22:15",
        "brief": (
            "昨晚 22:15，星尘古董钟表行老板陈启明发现展柜内价值 180 万的限量怀表「月相一号」失窃。"
            "报警系统未触发，正门锁完好无损。现场共有三名当晚出入过店铺的人员。"
        ),
        "locations": [
            {"id": "showroom", "name": "主展厅", "description": "玻璃展柜已打开，锁孔无撬痕。"},
            {"id": "workshop", "name": "后间修表台", "description": "摆满精密工具、润滑油和维修登记本。"},
            {"id": "security_room", "name": "监控与配电室", "description": "老式本地硬盘录像机，带断电备份电池。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "正门门禁刷卡记录",
                "location": "showroom",
                "initial": True,
                "summary": "21:18 学徒林川刷卡离开；21:42 顾问苏岚刷卡进入又于 21:55 离开；22:10 老板陈启明刷卡返回。",
                "forensic": {
                    "clock_audit": "门禁服务器 NTP 校准正常，误差 < 1 秒。21:42–21:55 苏岚停留 13 分钟期间，展柜防盗红外线处于「维修旁路」状态。",
                },
            },
            {
                "id": "E2",
                "name": "展厅监控录像片段",
                "location": "security_room",
                "initial": True,
                "summary": "画面时间戳显示 21:35–22:05 展厅一直无人进入。",
                "forensic": {
                    "metadata": "录像机内部时钟在 21:15 被手动拨慢了整整 40 分钟！画面中标注 21:35 的实际时间为 22:15，而实际 21:35–22:05 的片段被覆盖循环。",
                },
            },
            {
                "id": "E3",
                "name": "修表台废纸篓里的旁路短接线",
                "location": "workshop",
                "initial": False,
                "summary": "一根剪过的定制铜芯跳线，沾有薄荷味护手霜痕迹。",
                "forensic": {
                    "fingerprint": "跳线绝缘胶布内侧检出完整指纹，与学徒林川一致；同时表面检测到少量苏岚常用的薄荷护手霜成分（修表台共有）。",
                },
            },
            {
                "id": "E4",
                "name": "后窗透气格栅灰尘擦痕",
                "location": "workshop",
                "initial": False,
                "summary": "修表间通往巷子的窄透气窗内侧卡扣被提前拧松，窗台有向内踩踏的运动鞋印（42 码）。",
                "forensic": {
                    "shoeprint": "42 码灰底帆布鞋印，鞋底带修表台特有的金属碎屑。苏岚穿 37 码高跟鞋，保安赵刚穿 44 码皮靴，林川穿 42 码帆布鞋。",
                },
            },
            {
                "id": "E5",
                "name": "林川外卖订单小票",
                "location": "security_room",
                "initial": False,
                "summary": "监控室角落发现一张被揉成团的外卖单：21:25 送到巷口，但收货电话备注「放门卫室，别敲门」。",
                "forensic": {
                    "phone_trace": "订单下单 IP 位于钟表行 Wi-Fi，下单时间 21:05；21:28 林川手机基站仍停留在钟表行覆盖扇区，直到 22:06 才移动至其出租屋。",
                },
            },
        ],
        "suspects": [
            {
                "id": "lin_chuan",
                "name": "林川",
                "role": "修表学徒（24岁）",
                "avatar_color": "#5b7cfa",
                "initial_statement": "我 21:18 就打卡下班回家吃外卖了，不信可以查正门刷卡记录。苏岚姐 21:42 还回来过，她最熟悉展柜钥匙。",
                "persona": "表面老实紧张，反复强调正门刷卡记录和自己回家吃外卖；极力把怀疑引向回来取文件的苏岚。",
                "secrets": "欠下 35 万网贷。21:15 先把监控时钟拨慢 40 分钟、接好红外旁路，21:18 故意走正门刷卡制造离开假象，随后绕巷子从提前松开的修表间后窗潜回，等苏岚 21:55 走后于 21:58 拿走怀表离开。",
                "lies": [
                    {"claim": "21:18 打卡离开后就直接回家了", "contradicted_by": ["E4", "E5"]},
                    {"claim": "监控证明 21:35–22:05 展厅没人", "contradicted_by": ["E2"]},
                    {"claim": "不懂怎么关闭防盗红外线", "contradicted_by": ["E3"]},
                ],
                "crack_evidence": ["E2", "E3", "E4", "E5"],
                "crack_min_hits": 2,
                "confession_hint": "面对后窗 42 码鞋印/跳线指纹/手机基站铁证时崩溃，承认先拨慢录像机时钟再刷卡假装下班、从后窗潜回偷走怀表。",
            },
            {
                "id": "su_lan",
                "name": "苏岚",
                "role": "古董鉴定顾问（36岁）",
                "avatar_color": "#d97757",
                "initial_statement": "我 21:42 回来是因为忘拿明天拍卖会的鉴定证书，21:55 拿到就走了，根本没碰展柜。",
                "persona": "冷静干练，对被怀疑有点不耐烦，但证词基本诚实；隐瞒了自己顺手拍了客户竞拍底价表的私心。",
                "secrets": "回来取证书时顺手拍了老板桌上的拍卖底价表，但没有偷怀表，且离开时怀表还在展柜里。",
                "lies": [
                    {"claim": "回来只拿了鉴定证书，没做别的", "contradicted_by": ["E1"]},
                ],
                "crack_evidence": ["E1"],
                "crack_min_hits": 2,
                "confession_hint": "承认偷拍了底价表，但指出离开时怀表仍在柜内，且看到修表间门缝有微光。",
            },
            {
                "id": "zhao_gang",
                "name": "赵刚",
                "role": "街区夜班保安（48岁）",
                "avatar_color": "#3ca374",
                "initial_statement": "21:25 有外卖送到门卫室，我顺手替林川放着了。21:40 我去巡西街了，没进过店里。",
                "persona": "说话实在，记性清楚，愿意配合调查。",
                "secrets": "22:02 回门卫室时发现林川的外卖还没被拿走，22:05 才看到一个穿帆布鞋的人影从后巷匆匆出来顺手拎走了外卖。",
                "lies": [],
                "crack_evidence": ["E5"],
                "crack_min_hits": 1,
                "confession_hint": "看到外卖单后立刻想起：那份外卖直到 22:05 才被从后巷出来的林川拎走，彻底粉碎林川 21:18 回家的说法。",
            },
        ],
        "ground_truth": {
            "culprit_id": "lin_chuan",
            "culprit_name": "林川",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E2", "E3", "E4", "E5"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "林川声称 21:18 刷卡回家，但手机基站/外卖领取时间显示其 22:05 仍在钟表行后巷",
                "监控录像机时钟被拨慢 40 分钟，并非真正无人进入",
                "修表间后窗留有林川 42 码鞋印且红外旁路跳线有其指纹",
            ],
            "motive_keywords": ["网贷", "债务", "缺钱", "还债"],
        },
    },

    {
        "case_id": "case-002",
        "split": "train",
        "title": "雪夜山庄毒酒案",
        "difficulty": "standard",
        "category": "forensic_poison_transfer",
        "setting": "松岭温泉山庄宴会厅",
        "incident_time": "2026-12-03 20:10–20:40",
        "brief": (
            "药企创始人周秉坤在家庭晚宴上喝下自己专属的红酒后于 20:32 突发心脏骤停身亡。"
            "晚宴仅 4 人同席，所有红酒来自同一瓶刚开封的年份酒，其余三人饮用后安然无恙。"
        ),
        "locations": [
            {"id": "dining_hall", "name": "宴会主桌", "description": "四只高脚杯仍留在桌面，醒酒器内剩半瓶红酒。"},
            {"id": "pantry", "name": "备餐间", "description": "存放冰桶、餐具、清洁剂和周秉坤的随身药盒。"},
            {"id": "balcony", "name": "露台花槽", "description": "积雪覆盖，靠近备餐间侧门。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "四只高脚杯与醒酒器残液",
                "location": "dining_hall",
                "initial": True,
                "summary": "周秉坤杯底有微弱苦杏仁异味，其余三杯及醒酒器无异常。",
                "forensic": {
                    "toxicology": "醒酒器与其他三杯无毒；周秉坤杯内检出高浓度乌头碱，且杯沿内侧呈点状浓缩结晶，说明毒物最初附着在**冰块或杯壁**而非酒瓶内。",
                },
            },
            {
                "id": "E2",
                "name": "周秉坤日常降压药盒",
                "location": "pantry",
                "initial": True,
                "summary": "药盒放在备餐间柜台上，周秉坤饭前 20:05 吃过一粒。",
                "forensic": {
                    "toxicology": "药片成分正常，无毒物污染（排除通过药片下毒的红鲱鱼）。",
                },
            },
            {
                "id": "E3",
                "name": "备餐间特制球形冰模",
                "location": "pantry",
                "initial": False,
                "summary": "周秉坤习惯在红酒里放一颗特大球形冰，只有他的杯子加了冰。冰模表面已被匆忙冲洗。",
                "forensic": {
                    "toxicology": "硅胶冰模接缝处仍检出微量乌头碱残留！且只有 1 号格有残留，说明凶手提前定向冻好了「毒冰球」。",
                },
            },
            {
                "id": "E4",
                "name": "露台花槽雪地里的滴管瓶",
                "location": "balcony",
                "initial": False,
                "summary": "一个贴有实验室编号「LAB-09」的棕色微量滴管瓶被埋在雪下。",
                "forensic": {
                    "fingerprint": "瓶身被擦拭，但瓶盖内螺纹提取到植物学家许默的左手拇指指纹，试剂编号 LAB-09 登记领用人为研发总监许默。",
                },
            },
            {
                "id": "E5",
                "name": "股权变更草稿邮件",
                "location": "dining_hall",
                "initial": False,
                "summary": "周秉坤平板里未发出的邮件显示，他次日准备把临床专利署名权从许默转给侄子周扬，并解聘许默。",
                "forensic": {
                    "audit": "平板解锁记录显示 19:50 有人在主桌偷看过这封草稿，时间正是许默自称在露台抽烟的时段。",
                },
            },
        ],
        "suspects": [
            {
                "id": "xu_mo",
                "name": "许默",
                "role": "首席研发总监（41岁）",
                "avatar_color": "#a855f7",
                "initial_statement": "我和周总合作十年，今晚我只喝了醒酒器倒出的酒，根本没进过备餐间。19:50 我一直在露台抽烟，倒是厨师长一直守在备餐间。",
                "persona": "语气温和克制，用专业医学词汇显得客观理性，试图引导侦探去查药盒或厨师。",
                "secrets": "得知专利署名被夺，下午用自己领用的 LAB-09 乌头碱配了毒冰球冻在 1 号硅胶模里，晚宴前丢掉滴管瓶到花槽。19:50 根本没抽烟，而是潜回看邮件并确认毒冰已放入周秉坤杯中。",
                "lies": [
                    {"claim": "没碰过备餐间冰模，毒肯定在药里或厨师手里", "contradicted_by": ["E2", "E3"]},
                    {"claim": "从没带实验室毒物来山庄", "contradicted_by": ["E4"]},
                    {"claim": "19:50 在露台抽烟，不知专利要被撤换", "contradicted_by": ["E5"]},
                ],
                "crack_evidence": ["E3", "E4", "E5"],
                "crack_min_hits": 2,
                "confession_hint": "看到 LAB-09 滴管瓶指纹和冰模残留后沉默许久，承认因十年心血被周秉坤一纸邮件抹去而制作毒冰球定向下毒。",
            },
            {
                "id": "zhou_yang",
                "name": "周扬",
                "role": "侄子兼副总裁（31岁）",
                "avatar_color": "#f59e0b",
                "initial_statement": "大伯本来明天就要提拔我接管专利部，我哪有理由害他？不过 20:00 我看到许默从备餐间出来，手里还拿着手帕擦手。",
                "persona": "傲慢急躁，急于撇清自己，爱炫耀大伯看重自己。",
                "secrets": "挪用过市场部 50 万公款怕被查，但今晚确实没下毒；他目击许默 20:00 离开备餐间是真的。",
                "lies": [],
                "crack_evidence": ["E5"],
                "crack_min_hits": 1,
                "confession_hint": "证实大伯打算把专利署名权转给自己，且许默下午曾独自借口拿冰块进过备餐间。",
            },
            {
                "id": "he_lin",
                "name": "何琳",
                "role": "私人管家兼备餐负责人（38岁）",
                "avatar_color": "#14b8a6",
                "initial_statement": "晚宴前我给周总准备了药盒，也把冰桶端上桌。但球形冰是我 18:00 冻的，20:02 端给周总时只觉得 1 号格的冰颜色略微发雾。",
                "persona": "细致谨慎，害怕承担失职责任。",
                "secrets": "19:35 去接快递离开了备餐间 15 分钟，回来时门虚掩着，没敢说怕背锅。",
                "lies": [{"claim": "备餐间全程没离开过人", "contradicted_by": ["E3"]}],
                "crack_evidence": ["E3"],
                "crack_min_hits": 1,
                "confession_hint": "承认 19:35 离开过备餐间 15 分钟，回来发现 1 号冰模被动过且有许默常喷的雪松须后水味。",
            },
        ],
        "ground_truth": {
            "culprit_id": "xu_mo",
            "culprit_name": "许默",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E3", "E4", "E5"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "毒物不在醒酒器或药盒里，而是在周秉坤专属的 1 号球形冰模里定向投放",
                "雪地滴管瓶 LAB-09 登记领用人与瓶盖内螺纹指纹均为许默",
                "许默谎称不知专利变动且未进备餐间，但平板记录与管家证词证明其偷看邮件并趁空档作案",
            ],
            "motive_keywords": ["专利", "解聘", "署名", "心血", "撤换"],
        },
    },

    {
        "case_id": "case-003",
        "split": "train",
        "title": "云端机房代码泄密案",
        "difficulty": "standard",
        "category": "log_credential_spoofing",
        "setting": "极光科技核心算法研发区",
        "incident_time": "2026-11-19 01:10–01:40",
        "brief": (
            "凌晨 01:22，公司核心推理引擎源码包（4.2GB）被从内网构建服务器导出到外部对象存储。"
            "审计日志显示操作账号是高级工程师顾泽的工号，但顾泽坚称自己当晚在医院陪护母亲。"
        ),
        "locations": [
            {"id": "server_bay", "name": "核心构建机房", "description": "需要门禁卡 + 物理 USB Key 才能插盘导出。"},
            {"id": "dev_floor", "name": "研发 12 层工位区", "description": "顾泽、宋瑶、陆明三人工位相邻。"},
            {"id": "security_desk", "name": "安保与 VPN 审计台", "description": "记录 VPN 拨号、门禁与 SSH 登录日志。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "构建机 SSH 审计日志",
                "location": "security_desk",
                "initial": True,
                "summary": "01:18 账号 guze 通过内网跳板机登录构建服务器，01:22 执行打包外传脚本。",
                "forensic": {
                    "network": "该次 SSH 会话的源 MAC 地址属于研发 12 层会议室便携网口，而不是顾泽笔记本的 MAC；并且使用了 01:12 在机房本机生成的临时密钥。",
                },
            },
            {
                "id": "E2",
                "name": "医院急诊缴费单与停车记录",
                "location": "dev_floor",
                "initial": True,
                "summary": "顾泽提交了 00:45–02:30 在市中心医院的停车和缴费凭证。",
                "forensic": {
                    "authenticity": "医院电子票据验真通过，且 01:20 医院缴费窗口监控拍到顾泽本人刷卡，顾泽拥有完整不在场证明。",
                },
            },
            {
                "id": "E3",
                "name": "机房应急门手动刷卡日志",
                "location": "server_bay",
                "initial": False,
                "summary": "01:08 运维主管陆明的工卡刷开过机房门，01:15 离开。",
                "forensic": {
                    "access": "机房内网记录显示 01:10–01:14 陆明插拔了维护终端，并以 root 权限给顾泽账号写入了一枚临时 SSH 公钥（随即在 01:25 删除了历史命令）。",
                },
            },
            {
                "id": "E4",
                "name": "顾泽工位抽屉里的备份加密狗",
                "location": "dev_floor",
                "initial": False,
                "summary": "顾泽的备用 USB Key 仍在抽屉里，但外壳有刚插拔过的划痕。",
                "forensic": {
                    "usb_log": "USB Key 内置计数器显示 01:12 被使用过一次；抽屉钥匙仅顾泽本人和行政/运维应急钥匙柜有备份，01:05 应急钥匙柜被陆明刷卡打开过。",
                },
            },
            {
                "id": "E5",
                "name": "竞品猎头加密聊天截图（打印残页）",
                "location": "server_bay",
                "initial": False,
                "summary": "碎纸机卡纸槽里留有一角纸片：「……确认收到引擎包即付 80 万 USDT，记住嫁祸给核心 owner」。",
                "forensic": {
                    "printer": "残页底部的微点打印水印追溯到 12 层 3 号打印机，打印任务提交者为账号 luming。",
                },
            },
        ],
        "suspects": [
            {
                "id": "gu_ze",
                "name": "顾泽",
                "role": "核心算法工程师（29岁）",
                "avatar_color": "#38bdf8",
                "initial_statement": "日志虽然写着我的名字，但我整晚都在医院陪我妈打点滴！我电脑关在背包里带去了医院，根本不可能导出源码。",
                "persona": "焦急委屈，配合提供医院证明和设备。",
                "secrets": "之前和产品经理吵过架吐槽想跳槽，容易让人怀疑，但这次完全是被嫁祸。",
                "lies": [],
                "crack_evidence": ["E2"],
                "crack_min_hits": 1,
                "confession_hint": "提到前天陆明问过他备用 USB Key 放哪，说要做合规盘点。",
            },
            {
                "id": "lu_ming",
                "name": "陆明",
                "role": "基础设施运维主管（35岁）",
                "avatar_color": "#ef4444",
                "initial_statement": "01:08 我去机房只是处理空调告警，5 分钟就走了。SSH 日志清清楚楚写着 guze，你们别被他的医院票据糊弄，说不定是他提前写好了定时脚本。",
                "persona": "沉稳老练，懂技术话术，故意拿「定时任务/远程登录」误导调查方向。",
                "secrets": "因炒币爆仓接受竞品 80 万 USDT 买通，01:05 拿应急钥匙偷用顾泽备用 USB Key，01:08 进机房注入临时 SSH 密钥并借顾泽身份导出源码。",
                "lies": [
                    {"claim": "进机房只修了空调，没碰构建服务器", "contradicted_by": ["E3"]},
                    {"claim": "可能是顾泽远程或定时脚本干的", "contradicted_by": ["E1", "E2"]},
                    {"claim": "没碰过顾泽抽屉或 USB Key", "contradicted_by": ["E4"]},
                ],
                "crack_evidence": ["E1", "E3", "E4", "E5"],
                "crack_min_hits": 2,
                "confession_hint": "面对 root 注入临时密钥日志、应急钥匙柜刷卡记录及打印机微点水印，放弃狡辩承认受贿泄密并嫁祸顾泽。",
            },
            {
                "id": "song_yao",
                "name": "宋瑶",
                "role": "测试负责人（27岁）",
                "avatar_color": "#10b981",
                "initial_statement": "我加班到 00:55 才走，走之前看到陆明还在茶水间泡咖啡，说今晚要值守机房升级。",
                "persona": "直率，有条理。",
                "secrets": "半夜偷偷用公司 GPU 跑过个人开源小模型，担心被查所以一开始没说自己加班到 00:55 之后其实 01:06 回来拿过充电器。",
                "lies": [{"claim": "00:55 离开后就没回过 12 层", "contradicted_by": ["E4"]}],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "承认 01:06 返回拿充电器时撞见陆明正从应急钥匙柜前快步走向顾泽工位。",
            },
        ],
        "ground_truth": {
            "culprit_id": "lu_ming",
            "culprit_name": "陆明",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E3", "E4", "E5"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "顾泽有医院实景监控与票据证明 01:20 本人在医院，且 SSH 源 MAC 非顾泽设备",
                "陆明 01:05 开启应急钥匙柜取得顾泽备用 USB Key，01:08 进机房用 root 写入临时 SSH 公钥",
                "碎纸机残页的竞品交易内容打印微点指向陆明账号",
            ],
            "motive_keywords": ["受贿", "80万", "USDT", "炒币", "竞品", "卖源码"],
        },
    },

    {
        "case_id": "case-004",
        "split": "train",
        "title": "画廊名画掉包案",
        "difficulty": "standard",
        "category": "physical_substitution",
        "setting": "澄江当代艺术馆 B 厅",
        "incident_time": "2026-10-25 17:30–18:45",
        "brief": (
            "画展闭馆清点时，策展人发现主打油画《秋潮》变成了高仿印刷品。"
            "真迹重 6.8 公斤且画框装有重力传感器，系统全程未报摘画告警。"
        ),
        "locations": [
            {"id": "hall_b", "name": "B 展厅画墙", "description": "画作仍挂在原位，重力报警灯常绿。"},
            {"id": "storage", "name": "恒温库房与装裱间", "description": "堆放画框、配重铅条、包装纸箱。"},
            {"id": "loading_dock", "name": "货运卸货口", "description": "18:00–18:30 有一辆画廊合作物流车运走空展板。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "画框重力传感器后台曲线",
                "location": "hall_b",
                "initial": True,
                "summary": "传感器全程稳定在 6.8kg，未出现归零报警。",
                "forensic": {
                    "sensor": "细看采样日志：17:48 出现过持续 1.8 秒的 7.4kg 瞬时尖峰随后回落到 6.8kg——说明有人先在挂钩上叠加配重再取下原画（传感器仅对 <5kg 报警，对超重不报警）。",
                },
            },
            {
                "id": "E2",
                "name": "假画背面装裱结构",
                "location": "hall_b",
                "initial": True,
                "summary": "假画尺寸与真迹一致，摸起来沉甸甸的。",
                "forensic": {
                    "material": "假画内框夹层塞了 4 根特制铅条把重量精准配到 6.8kg；封边热熔胶尚未完全硬化，制作时间不超过 3 小时。",
                },
            },
            {
                "id": "E3",
                "name": "装裱间热熔胶枪与铅条碎屑",
                "location": "storage",
                "initial": False,
                "summary": "一把温热的工业热熔胶枪旁有刚切下的铅条边角料和一把美工刀。",
                "forensic": {
                    "trace": "美工刀柄指纹属于修复师沈哲；装裱间电子秤记录 17:20 曾反复称量「6.80kg」。",
                },
            },
            {
                "id": "E4",
                "name": "货运口空展板包装箱",
                "location": "loading_dock",
                "initial": False,
                "summary": "司机老孙 18:15 运走 3 块泡沫展板，运单由沈哲签字放行。",
                "forensic": {
                    "weight": "货运口地磅记录显示该批「空展板」比入馆时重了 6.6kg，刚好等于剥离外框的真迹画布加木内框重量；且收货地址是沈哲租用的城郊画室。",
                },
            },
        ],
        "suspects": [
            {
                "id": "shen_zhe",
                "name": "沈哲",
                "role": "驻馆油画修复师（34岁）",
                "avatar_color": "#8b5cf6",
                "initial_statement": "闭馆前我一直在库房整理清漆，B 厅重力报警器都没响，真迹肯定是在运输进馆前就早被掉包了！",
                "persona": "博学斯文，用「入馆前就被掉包」的逻辑转移视线，极力避免讨论闭馆前两小时。",
                "secrets": "利用自己熟悉重力传感器只报低重不报超重的漏洞，17:20 在装裱间给高仿画塞铅条配重到 6.8kg，17:48 趁展厅换班先挂假画叠重再摘真迹，把真迹夹在空展板箱里签字让不明真相的司机运往自己城郊画室。",
                "lies": [
                    {"claim": "重力传感器没报警，不可能在馆内掉包", "contradicted_by": ["E1", "E2"]},
                    {"claim": "真迹早就不是真的，假画不是今天做的", "contradicted_by": ["E2", "E3"]},
                    {"claim": "货运车只运了空展板，跟我无关", "contradicted_by": ["E4"]},
                ],
                "crack_evidence": ["E1", "E2", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对 17:48 7.4kg 超重尖峰、未硬化的热熔胶、电子秤 6.80kg 记录和地磅多出的 6.6kg 货物，彻底认罪。",
            },
            {
                "id": "tang_wei",
                "name": "唐薇",
                "role": "策展人（32岁）",
                "avatar_color": "#ec4899",
                "initial_statement": "这幅画是我花半年谈下来的借展品，17:00 VIP 导览时我亲眼用紫外灯照过落款荧光标记，那时绝对是真迹！",
                "persona": "焦虑崩溃，怕职业生涯毁掉。",
                "secrets": "17:45–17:55 擅自去楼下咖啡厅见前男友，导致 B 厅出现了 10 分钟无人看管空窗。",
                "lies": [{"claim": "17:30 到 18:00 我一直在 B 厅盯场", "contradicted_by": ["E1"]}],
                "crack_evidence": ["E1"],
                "crack_min_hits": 1,
                "confession_hint": "承认 17:45 离岗 10 分钟喝咖啡，回来时正好看见沈哲推着装裱车从 B 厅侧门出来。",
            },
            {
                "id": "sun_bo",
                "name": "孙波",
                "role": "合作物流司机（45岁）",
                "avatar_color": "#64748b",
                "initial_statement": "我按沈老师签的放行单拉了三块空展板去城郊仓库，上车时是觉得中间那箱挺沉，沈老师说是木框架。",
                "persona": "老实巴交，一问就全倒出来。",
                "secrets": "根本不知道箱子里藏了真迹。",
                "lies": [],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "拿出手机里的签收地址，证实收货仓库联系人正是沈哲本人。",
            },
        ],
        "ground_truth": {
            "culprit_id": "shen_zhe",
            "culprit_name": "沈哲",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "传感器 17:48 出现 7.4kg 超重尖峰，证明凶手在馆内通过叠加配重绕过低重报警完成掉包",
                "假画夹层铅条与未硬化热熔胶、装裱间 6.80kg 称重记录和美工刀指纹指向沈哲",
                "沈哲签字放行的空展板地磅超重 6.6kg 且发往其个人城郊画室",
            ],
            "motive_keywords": ["真迹", "掉包", "私吞", "变卖", "盗窃"],
        },
    },

    {
        "case_id": "case-005",
        "split": "train",
        "title": "跨江夜渡船舱失踪案",
        "difficulty": "hard",
        "category": "staged_disappearance_and_murder",
        "setting": "江海轮渡「海鸥号」VIP 舱层",
        "incident_time": "2026-11-29 22:40–23:20",
        "brief": (
            "航运商人郑涛在夜渡途中失踪，甲板护栏留有他的大衣和一封打印的「债务压力大，自愿跳江」遗书。"
            "船方初步怀疑跳江自杀，但船舱多处细节透着诡异。"
        ),
        "locations": [
            {"id": "cabin_302", "name": "302 VIP 船舱", "description": "郑涛的舱室，门从内侧反锁，桌上放着打印遗书。"},
            {"id": "deck", "name": "三层右舷甲板", "description": "大风，护栏上挂着郑涛的羊毛大衣。"},
            {"id": "crew_corridor", "name": "船员通道与冷库", "description": "连接 VIP 层与货舱的内部铁门。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "302 舱桌上的打印遗书",
                "location": "cabin_302",
                "initial": True,
                "summary": "A4 纸打印，称因资金链断裂轻生，末尾签了「郑涛」二字。",
                "forensic": {
                    "handwriting": "签名笔迹经放大比对有明显慢速描摹顿点，系伪造；且 A4 纸带船务办公室专用的浅蓝水印，郑涛舱内并无打印机。",
                },
            },
            {
                "id": "E2",
                "name": "护栏上的羊毛大衣",
                "location": "deck",
                "initial": True,
                "summary": "大衣整齐搭在护栏上，口袋里是空的。",
                "forensic": {
                    "fabric": "大衣领口与袖口在 23:00 大风小雨的甲板上竟完全干燥，说明大衣是 23:18 报警前才被临时放上去的，并非 22:45 跳江时脱下。",
                },
            },
            {
                "id": "E3",
                "name": "302 舱阳台的鱼线与门栓划痕",
                "location": "cabin_302",
                "initial": False,
                "summary": "内侧反锁插销金属槽有细微横向新划痕，门缝下方卡着半寸透明尼龙线。",
                "forensic": {
                    "mechanics": "典型的从门外用鱼线拉动内侧插销制造「密室反锁」的痕迹。",
                },
            },
            {
                "id": "E4",
                "name": "冷库门把手的血迹与镇静剂安瓿",
                "location": "crew_corridor",
                "initial": False,
                "summary": "船员通道冷库门口有一小滴被拖把漏擦的暗红血渍，垃圾桶内有空氯胺酮安瓿瓶。",
                "forensic": {
                    "dna": "血迹 DNA 属于郑涛；安瓿瓶外侧提取到船副兼商业合伙人齐远山的指纹，冷库温控日志显示 22:55 有人刷船副卡进出冷库 6 分钟。",
                },
            },
        ],
        "suspects": [
            {
                "id": "qi_yuanshan",
                "name": "齐远山",
                "role": "大副兼郑涛航运合伙人（43岁）",
                "avatar_color": "#e11d48",
                "initial_statement": "郑涛最近欠了银行几千万，上船前情绪就很差。我 22:40 一直在驾驶台当班，23:15 听说找不到人，跟大家一起在甲板看到他的大衣。",
                "persona": "威严镇定，用船长室权威压人，一口咬定是债务自杀。",
                "secrets": "与郑涛合伙走私分赃不均且被郑涛威胁举报，22:45 在 302 舱下药迷晕并杀害郑涛，用鱼线制造舱门反锁，22:55 刷卡把尸体藏进冷库，用船务办公室打印机伪造遗书，23:18 放上干燥大衣伪装跳江。",
                "lies": [
                    {"claim": "遗书和反锁舱门证明是郑涛自杀", "contradicted_by": ["E1", "E3"]},
                    {"claim": "22:40–23:15 一直在驾驶台当班没离开", "contradicted_by": ["E4"]},
                    {"claim": "郑涛 22:45 就从甲板跳下去了", "contradicted_by": ["E2", "E4"]},
                ],
                "crack_evidence": ["E1", "E2", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对冷库刷卡记录、安瓿指纹、假遗书和干大衣，心理防线彻底瓦解，交代尸体藏在冷库以及合谋分赃反目的经过。",
            },
            {
                "id": "bai_lu",
                "name": "白露",
                "role": "郑涛秘书（28岁）",
                "avatar_color": "#06b6d4",
                "initial_statement": "郑总根本没有债务危机！我们上周刚回款 4000 万，他上船前还让我订了明早的庆功宴，绝不可能自杀。",
                "persona": "警觉果断，强烈质疑自杀结论。",
                "secrets": "知道郑涛手上有齐远山私吞运费的账本，原本想私下拿账本换升职，所以一开始没直接点名齐远山。",
                "lies": [{"claim": "不知道郑涛和谁有矛盾", "contradicted_by": ["E1"]}],
                "crack_evidence": ["E1"],
                "crack_min_hits": 1,
                "confession_hint": "透露郑涛今晚约齐远山 22:40 在 302 舱摊牌私吞运费账本，且船务办公室打印机只有船长和大副有钥匙。",
            },
            {
                "id": "wu_di",
                "name": "吴迪",
                "role": "值班水手（23岁）",
                "avatar_color": "#84cc16",
                "initial_statement": "22:50 齐大副说去卫生间离开了驾驶台大概 20 分钟，回来时袖口有点湿，说甲板风大。",
                "persona": "有点怕大副，但实话实说。",
                "secrets": "没敢主动举报大副离岗，问到就会说实话。",
                "lies": [],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "明确证实齐远山 22:50–23:10 离岗整整 20 分钟，驾驶台当时只有自己一人。",
            },
        ],
        "ground_truth": {
            "culprit_id": "qi_yuanshan",
            "culprit_name": "齐远山",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "遗书笔迹伪造且使用船务办公室专用纸，302 舱反锁为尼龙鱼线伪造密室",
                "雨夜甲板大衣完全干燥，说明 23:18 才临时摆放伪装跳江",
                "齐远山谎称全程在驾驶台，但 22:55 刷卡进冷库，冷库外有郑涛血迹与带其指纹的镇静剂瓶",
            ],
            "motive_keywords": ["账本", "分赃", "私吞", "举报", "摊牌"],
        },
    },

    {
        "case_id": "case-006",
        "split": "train",
        "title": "医学院标本室纵火案",
        "difficulty": "hard",
        "category": "arson_coverup",
        "setting": "南川医学院药理楼三层标本与档案室",
        "incident_time": "2026-10-12 19:20–19:45",
        "brief": (
            "药理楼三层档案室突发火情，自动喷淋扑灭明火后，临床三期原始实验记录册已被烧毁大半。"
            "消防初看疑似老旧排插短路引发，但起火点位置很不自然。"
        ),
        "locations": [
            {"id": "archive_room", "name": "三层档案室", "description": "金属档案柜敞开，烧焦的实验记录堆在排插旁。"},
            {"id": "lab_305", "name": "305 药理实验室", "description": "紧邻档案室，存放无水乙醇和定时加热装置。"},
            {"id": "stairs", "name": "东侧消防楼梯", "description": "没有监控，直通一楼停车场。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "烧熔的排插与电线残骸",
                "location": "archive_room",
                "initial": True,
                "summary": "排插外壳碳化严重，看起来像起火源。",
                "forensic": {
                    "fire_cause": "铜导线断面无电气短路特有的熔珠！反而在记录册底部纸灰中检出高浓度**无水乙醇助燃剂**，说明有人故意把记录册挪到排插旁浇酒精点火伪装短路。",
                },
            },
            {
                "id": "E2",
                "name": "档案室门锁日志",
                "location": "archive_room",
                "initial": True,
                "summary": "19:05 博士生周宁刷卡进入、19:12 离开；19:28 烟感报警触发。",
                "forensic": {
                    "lock": "门禁仅记录外部刷卡；19:12 后电子锁未再刷卡，但机械应急锁芯在 19:18 有转动记录（需物理钥匙）。",
                },
            },
            {
                "id": "E3",
                "name": "烧残的镍铬电阻丝与蓝牙定时开关",
                "location": "archive_room",
                "initial": False,
                "summary": "灰烬深处藏着一块耐高温陶瓷片和烧焦的微型蓝牙延时点火模块。",
                "forensic": {
                    "hardware": "蓝牙模块 MAC 曾与副教授马宏伟的个人手机配对；模块设定在 19:25 通电发热引燃酒精棉，延时 7 分钟让纵火者有时间制造不在场证明。",
                },
            },
            {
                "id": "E4",
                "name": "临床数据核查通知单与物理钥匙登记",
                "location": "lab_305",
                "initial": False,
                "summary": "马宏伟办公桌压着一份次日 09:00 外部伦理委员会抽查三期原始记录的通知；物理钥匙柜记录 18:50 马宏伟借走档案室备用钥匙未还。",
                "forensic": {
                    "audit": "残存未烧透的一页记录显示，马宏伟课题组多组小鼠不良反应数据被手工涂改，正是他急于销毁的对象。",
                },
            },
        ],
        "suspects": [
            {
                "id": "ma_hongwei",
                "name": "马宏伟",
                "role": "药理系副教授（46岁）",
                "avatar_color": "#f97316",
                "initial_statement": "19:25 起火时我正在一楼礼堂参加学术晚宴，全系老师都能作证！周宁 19:12 最后离开档案室，估计是他忘关电暖器导致排插短路。",
                "persona": "老练体面，拿「19:25 全系老师作证我在晚宴」当绝对挡箭牌，顺势甩锅给学生周宁。",
                "secrets": "临床三期数据造假，怕次日抽查败露。18:50 借物理钥匙，19:18 走无监控消防楼梯开机械锁进入，浇无水乙醇并放下蓝牙延时点火器（设定 19:25 点火），19:22 赶到一楼礼堂制造完美不在场证明。",
                "lies": [
                    {"claim": "是排插短路意外起火", "contradicted_by": ["E1", "E3"]},
                    {"claim": "19:25 我在晚宴，不可能纵火", "contradicted_by": ["E3"]},
                    {"claim": "没进过档案室也没借过钥匙", "contradicted_by": ["E2", "E4"]},
                ],
                "crack_evidence": ["E1", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对蓝牙定时点火器的手机配对记录、19:18 机械锁记录和造假残页，低头承认纵火销毁造假数据。",
            },
            {
                "id": "zhou_ning",
                "name": "周宁",
                "role": "博士生（26岁）",
                "avatar_color": "#3b82f6",
                "initial_statement": "我 19:05 进去只是放回二期对照组样本表，19:12 离开时排插根本没插电暖器！马老师怎么能赖我？",
                "persona": "紧张愤怒，但时间线清晰。",
                "secrets": "发现过马老师数据异常，偷偷复印了两页藏在宿舍但不敢举报。",
                "lies": [],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "拿出手机里拍下的原始数据对比照，直接坐实马宏伟涂改临床三期数据的动机。",
            },
            {
                "id": "lin_mei",
                "name": "林梅",
                "role": "实验员（39岁）",
                "avatar_color": "#22c55e",
                "initial_statement": "305 实验室的无水乙醇下午少了半瓶，马老师 19:00 说要拿去擦显微镜镜头。另外他 19:23 才气喘吁吁进一楼礼堂，不是从一开始就在。",
                "persona": "记性好，注重实验耗材台账。",
                "secrets": "无隐瞒。",
                "lies": [],
                "crack_evidence": ["E1"],
                "crack_min_hits": 1,
                "confession_hint": "确认马宏伟 19:00 领走半瓶无水乙醇且 19:23 才满头大汗赶到礼堂。",
            },
        ],
        "ground_truth": {
            "culprit_id": "ma_hongwei",
            "culprit_name": "马宏伟",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "排插无短路熔珠且检出无水乙醇，实为人为纵火伪装短路",
                "灰烬中的蓝牙定时点火器与马宏伟手机配对，延迟至 19:25 点火制造其在礼堂的不在场证明",
                "马宏伟借走物理钥匙于 19:18 开机械锁进入，动机是销毁次日被抽查的临床造假记录",
            ],
            "motive_keywords": ["造假", "抽查", "销毁", "涂改", "临床"],
        },
    },

    # ===================== TEST (3 unseen cases) =====================
    {
        "case_id": "case-007",
        "split": "test",
        "title": "交响乐团小提琴破坏案",
        "difficulty": "standard",
        "category": "sound_alibi_and_tool_trace",
        "setting": "滨海音乐厅后台首席化妆间",
        "incident_time": "2026-12-10 19:00–19:25",
        "brief": (
            "新年音乐会开演前 15 分钟，首席小提琴手秦婉发现自己价值百万的古董小提琴音柱被恶意撬断、琴码断裂，无法登台。"
            "首席化妆间门外走廊有监控，显示 19:00–19:25 期间只有替补乐手方晴和调音师老严进入过。"
        ),
        "locations": [
            {"id": "dressing_room", "name": "首席化妆间", "description": "琴盒摊开，断裂的琴码旁有一小片松香粉。"},
            {"id": "prop_room", "name": "相邻道具储藏间", "description": "与首席化妆间共用一堵带检修口的通风隔墙。"},
            {"id": "corridor", "name": "后台监控与门禁室", "description": "记录走廊画面与刷卡进出。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "走廊监控与进出时间",
                "location": "corridor",
                "initial": True,
                "summary": "19:05 调音师老严进化妆间 3 分钟；19:12 替补方晴敲门送谱子停留 1 分钟即出；19:22 秦婉返回发现琴坏。",
                "forensic": {
                    "video": "19:08 老严出来时手里拎着空工具箱；19:13 方晴出来时双手空空、神色平静。值得注意的是，隔壁道具间门在 19:14 被指挥助理江辰刷卡打开，直到 19:21 才出来。",
                },
            },
            {
                "id": "E2",
                "name": "琴盒内的断裂音柱与微痕",
                "location": "dressing_room",
                "initial": True,
                "summary": "音柱是被细长金属钩从 f 孔伸入硬生生顶断的，琴盒内壁沾有一点红色漆屑。",
                "forensic": {
                    "trace": "红色漆屑并非调音师工具所有，而是舞台指挥台/谱架专用暗红金属漆，刮痕来自一把带红漆柄的细长「谱架调节钩」。",
                },
            },
            {
                "id": "E3",
                "name": "通风隔墙检修口",
                "location": "prop_room",
                "initial": False,
                "summary": "道具间通往首席化妆间的低位通风检修板螺丝刚被拧过，板后灰尘被擦出人体爬行痕迹。",
                "forensic": {
                    "fiber": "检修口毛刺勾住一根深蓝色丝绒西装纤维和一枚袖扣漆片，与指挥助理江辰当晚穿的演出西装完全一致。",
                },
            },
            {
                "id": "E4",
                "name": "江辰与演出商的私下短信",
                "location": "prop_room",
                "initial": False,
                "summary": "道具间角落遗落一部备用工作机，显示江辰收了替补方晴父亲（赞助商）的好处费，承诺让方晴「自然顶替」上台独奏。",
                "forensic": {
                    "metadata": "工作机实名绑定江辰；19:10 发给江辰的最后一条消息写着「老严和方晴都进过门了，动静趁现在」。方晴本人对此并不知情。",
                },
            },
        ],
        "suspects": [
            {
                "id": "fang_qing",
                "name": "方晴",
                "role": "副首席 / 替补小提琴手（25岁）",
                "avatar_color": "#ec4899",
                "initial_statement": "我 19:12 只是把修改后的总谱送去化妆间，秦老师不在我就放桌上走了，我根本没打开琴盒！虽然我父亲是赞助商，但我从没想靠破坏别人的琴上台。",
                "persona": "倔强委屈，动机表面上最大（明显红鲱鱼），但确实无辜。",
                "secrets": "知道父亲一直想托关系让自己演独奏，为此和父亲吵过架，但完全不知道江辰收钱动手。",
                "lies": [],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "看到备用机信息后震惊，证实江辰下午曾主动催她 19:12 去送乐谱（故意制造她进门的监控记录当替罪羊）。",
            },
            {
                "id": "yan_shifu",
                "name": "严建国",
                "role": "乐团资深调音师（56岁）",
                "avatar_color": "#14b8a6",
                "initial_statement": "19:05 我检查完弦轴和音柱，一切完美才关上琴盒锁扣离开的。那种粗糙撬断手法绝对不是懂琴的人干的。",
                "persona": "专业淡定，爱护乐器。",
                "secrets": "无隐瞒。",
                "lies": [],
                "crack_evidence": ["E2"],
                "crack_min_hits": 1,
                "confession_hint": "一眼认出红色漆屑是指挥助理随身带的那种红柄谱架调节钩，绝不是专业音柱安装器。",
            },
            {
                "id": "jiang_chen",
                "name": "江辰",
                "role": "指挥助理（30岁）",
                "avatar_color": "#ef4444",
                "initial_statement": "监控清清楚楚显示我根本没进过首席化妆间！19:14 我在隔壁道具间核对谱架，你们应该去问最有动机的方晴。",
                "persona": "精明圆滑，死咬「没走正门监控」这一条不在场证明，极力甩锅方晴。",
                "secrets": "收了赞助商 15 万暗箱操作费，特意安排方晴 19:12 送谱留下监控记录，19:14 自己进隔壁道具间，从通风检修口钻入首席化妆间用红柄谱架钩毁琴后原路爬回。",
                "lies": [
                    {"claim": "监控证明我没进过首席化妆间", "contradicted_by": ["E3"]},
                    {"claim": "在道具间只是核对谱架，没碰过琴", "contradicted_by": ["E2", "E3"]},
                    {"claim": "和赞助商没私下利益往来", "contradicted_by": ["E4"]},
                ],
                "crack_evidence": ["E2", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对检修口西装纤维、红漆柄痕和备用机聊天记录，承认收钱钻通风口毁琴并嫁祸方晴。",
            },
        ],
        "ground_truth": {
            "culprit_id": "jiang_chen",
            "culprit_name": "江辰",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "江辰虽未走化妆间正门，但 19:14–19:21 在隔壁道具间通过通风检修口爬入，留下西装纤维",
                "琴盒内红漆碎屑来自指挥助理专用红柄谱架调节钩，非调音师工具",
                "江辰备用机记录显示其收赞助商钱故意诱导方晴 19:12 露面当替罪羊",
            ],
            "motive_keywords": ["赞助商", "收钱", "好处费", "独奏", "替补"],
        },
    },

    {
        "case_id": "case-008",
        "split": "test",
        "title": "生物温室罕见兰花失窃案",
        "difficulty": "hard",
        "category": "two_person_collusion",
        "setting": "青岚植物研究所 3 号恒温玻璃房",
        "incident_time": "2026-11-14 04:15–04:45",
        "brief": (
            "清晨 05:00，研究所培育八年的孤本兰花「翡翠冠」连盆消失。"
            "玻璃房需双人生物识别（主管指纹 + 值班员虹膜）同时在 30 秒内验证才能开门，系统记录 04:26 门曾被「正常」开启。"
        ),
        "locations": [
            {"id": "greenhouse", "name": "3 号恒温玻璃房", "description": "花架空着，地面留有一滩喷淋水渍。"},
            {"id": "control_hub", "name": "门禁与环境监控室", "description": "保存双人验证日志和湿度喷雾记录。"},
            {"id": "dorm_gate", "name": "园区北门保安亭", "description": "通往外部公路的唯一通道。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "双人生物识别门禁日志",
                "location": "control_hub",
                "initial": True,
                "summary": "04:26:10 温室主管韩冬指纹通过；04:26:24 值班员程毅虹膜通过；04:29 门关闭。",
                "forensic": {
                    "biometric": "指纹模组活体检测正常，虹膜验证正常，均非伪造硅胶膜——说明韩冬和程毅**本人都在 04:26 同时到场开门**！",
                },
            },
            {
                "id": "E2",
                "name": "自动喷雾与遮蔽日志",
                "location": "control_hub",
                "initial": False,
                "summary": "04:25 玻璃房雾化加湿器被手动调至最大（能见度降至 1 米），遮挡了室内监控。",
                "forensic": {
                    "operator": "手动开启雾化的是中控台本地操作，登录账号正是夜班值班员程毅。",
                },
            },
            {
                "id": "E3",
                "name": "北门快递冷链箱登记",
                "location": "dorm_gate",
                "initial": False,
                "summary": "04:40 一辆自称取「土壤样本」的面包车开出北门，放行单签字人为韩冬。",
                "forensic": {
                    "payment": "冷链箱内置温控器绑定手机号归属外地花卉黑市买家；且 04:10 韩冬与程毅各自银行卡均收到同一境外账户转入的 12 万定金。",
                },
            },
            {
                "id": "E4",
                "name": "博士后叶青的夜间实验记录",
                "location": "greenhouse",
                "initial": True,
                "summary": "叶青昨晚 23:30 在 3 号房采过叶片样本，曾因发表论文顺序与韩冬争吵。",
                "forensic": {
                    "alibi": "宿舍楼门禁与校园网日志显示叶青 00:10 回宿舍后直到 07:30 未外出，排除叶青嫌疑。",
                },
            },
        ],
        "suspects": [
            {
                "id": "han_dong",
                "name": "韩冬",
                "role": "温室主管（42岁）",
                "avatar_color": "#f59e0b",
                "initial_statement": "凌晨四点我在宿舍睡觉呢！肯定是有人盗用了我的指纹膜，叶青昨晚最后去过温室，而且一直记恨我。",
                "persona": "先发制人指责叶青和「指纹膜伪造」，试图单推给外贼。",
                "secrets": "与值班员程毅合谋盗卖孤本兰花：04:25 程毅开最大雾化遮监控，04:26 两人共同通过活体双人验证抱走花盆，韩冬签放行单送出北门，两人平分黑市款。",
                "lies": [
                    {"claim": "有人用假指纹膜冒充我开门", "contradicted_by": ["E1"]},
                    {"claim": "凌晨四点一直在宿舍没出过门", "contradicted_by": ["E1", "E3"]},
                ],
                "crack_evidence": ["E1", "E3"],
                "crack_min_hits": 2,
                "confession_hint": "面对活体生物认证、北门亲笔放行单和 12 万定金流水，承认与程毅合谋盗卖兰花。",
            },
            {
                "id": "cheng_yi",
                "name": "程毅",
                "role": "夜班值班员（29岁）",
                "avatar_color": "#a855f7",
                "initial_statement": "04:20 我打了个盹，醒来发现监控全起雾了，系统自己跳故障报警，我根本没去过 3 号玻璃房！",
                "persona": "装糊涂推说系统故障和打瞌睡。",
                "secrets": "与韩冬合谋，亲手调大雾化并在 04:26 刷虹膜开门。",
                "lies": [
                    {"claim": "加湿器是系统故障自动起雾", "contradicted_by": ["E2"]},
                    {"claim": "没刷过虹膜进 3 号房", "contradicted_by": ["E1"]},
                ],
                "crack_evidence": ["E1", "E2", "E3"],
                "crack_min_hits": 2,
                "confession_hint": "看到中控台手动开雾记录、活体虹膜日志与同源 12 万转账后当场招供，供出韩冬是主谋、自己是共犯。",
            },
            {
                "id": "ye_qing",
                "name": "叶青",
                "role": "博士后研究员（30岁）",
                "avatar_color": "#22c55e",
                "initial_statement": "我是和韩主管吵过论文署名，但偷孤本花对我毫无意义，我 00:10 就回宿舍睡觉了，宿舍门禁可查。",
                "persona": "坦荡直接，明显是红鲱鱼。",
                "secrets": "无作案行为。",
                "lies": [],
                "crack_evidence": ["E4"],
                "crack_min_hits": 1,
                "confession_hint": "提醒侦探玻璃房必须活体指纹+虹膜同时验证，单人绝不可能得手，一定是内部两人串通。",
            },
        ],
        "ground_truth": {
            "culprit_id": "han_dong+cheng_yi",
            "culprit_name": "韩冬与程毅（双人共谋）",
            "culprit_ids": ["han_dong", "cheng_yi"],
            "verdict_type": "collusion",
            "key_evidence_ids": ["E1", "E2", "E3"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "双人活体生物验证（指纹+虹膜）均为本人通过，粉碎假指纹膜与打瞌睡说辞",
                "程毅 04:25 手动调大加湿雾化遮挡室内监控",
                "韩冬签发 04:40 北门放行单，且二人 04:10 收到同一黑市买家各 12 万定金",
            ],
            "motive_keywords": ["黑市", "盗卖", "定金", "共谋", "平分", "12万"],
        },
    },

    {
        "case_id": "case-009",
        "split": "test",
        "title": "拍卖行天价青瓷碎裂案",
        "difficulty": "standard",
        "category": "insurance_fraud_insider",
        "setting": "恒信拍卖行预展密室",
        "incident_time": "2026-12-16 15:10–15:30",
        "brief": (
            "估值 600 万的宋代青瓷瓶在预展密室内摔成碎片，已投保 800 万高额损坏险。"
            "委托人杜明哲痛哭流涕指控实习生小莫碰倒了展台，但碎片形态与展台受力痕迹异常。"
        ),
        "locations": [
            {"id": "preview_room", "name": "VIP 预展密室", "description": "瓷瓶碎片散落在绒布地毯上，木展台倾倒。"},
            {"id": "appraisal_desk", "name": "鉴定台与保险档案柜", "description": "存放鉴定书和保单。"},
            {"id": "restroom_bin", "name": "贵宾洗手间", "description": "距离预展密室 5 米。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "青瓷碎片断面",
                "location": "preview_room",
                "initial": True,
                "summary": "数十块青瓷碎片，看似因摔落碎裂。",
                "forensic": {
                    "material": "热释光快检显示这只碎掉的瓷瓶胎釉年代为**近五年现代仿品**！且瓶底有一处用硬物预先敲裂的旧粘合线，轻碰即碎。",
                },
            },
            {
                "id": "E2",
                "name": "保单与鉴定补充记录",
                "location": "appraisal_desk",
                "initial": True,
                "summary": "委托人杜明哲 5 天前突击把保额从 300 万提高到 800 万，并指定「仅赔付全损」。",
                "forensic": {
                    "finance": "杜明哲名下地产公司本月面临 750 万到期债务，且其 3 个月前已把真正的高仿旧账单销毁。",
                },
            },
            {
                "id": "E3",
                "name": "展台底部松动的调平螺丝",
                "location": "preview_room",
                "initial": False,
                "summary": "木展台左前脚的调节螺母被故意旋出 1.5 厘米，只要有人走近轻微震动就会倾倒。",
                "forensic": {
                    "fingerprint": "螺母表面检出杜明哲右手食指和中指指纹，且展台内侧粘有一根用于暗中拉倒的透明鱼线残段。",
                },
            },
            {
                "id": "E4",
                "name": "洗手间垃圾桶里的鱼线轴",
                "location": "restroom_bin",
                "initial": False,
                "summary": "一卷刚剪断的透明鱼线与杜明哲手帕包在一起丢在废纸篓里。",
                "forensic": {
                    "match": "鱼线断口与展台内侧残段物理吻合。",
                },
            },
        ],
        "suspects": [
            {
                "id": "du_mingzhe",
                "name": "杜明哲",
                "role": "拍品委托人（51岁）",
                "avatar_color": "#e11d48",
                "initial_statement": "我这传家宝宋瓷就这么被你们实习生撞碎了！你们拍卖行和保险公司必须全额赔我 800 万！",
                "persona": "情绪激昂、盛气凌人，靠大声索赔施加压力。",
                "secrets": "公司资金链断裂，拿现代仿品冒充真迹并突击加保 800 万全损险，趁预展拧松展台螺丝并绑鱼线，等实习生经过时暗中拉倒制造「意外撞碎」骗保。",
                "lies": [
                    {"claim": "摔碎的是货真价实的宋代传家宝", "contradicted_by": ["E1"]},
                    {"claim": "是实习生莽撞撞倒了牢固的展台", "contradicted_by": ["E3", "E4"]},
                ],
                "crack_evidence": ["E1", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对现代仿品检测报告、展台螺丝指纹和吻合的鱼线断口，脸色煞白承认自导自演骗取 800 万保费。",
            },
            {
                "id": "mo_ran",
                "name": "莫然",
                "role": "拍卖行实习生（22岁）",
                "avatar_color": "#38bdf8",
                "initial_statement": "我端茶走过时离展台至少还有半米，根本没碰到它，它自己突然往我这边一歪就倒了！",
                "persona": "委屈吓坏了，急切想自证清白。",
                "secrets": "无隐瞒。",
                "lies": [],
                "crack_evidence": ["E3"],
                "crack_min_hits": 1,
                "confession_hint": "回忆起展台倒下前 2 秒杜明哲正站在门边把手背在身后拉了一下。",
            },
            {
                "id": "lin_yuan",
                "name": "林渊",
                "role": "初审鉴定师（47岁）",
                "avatar_color": "#64748b",
                "initial_statement": "当初杜总只让隔着防尘罩做目测初估，催着签预展协议，我还觉得他太急着提高保额了。",
                "persona": "懊恼自责，怕承担初审疏忽责任。",
                "secrets": "碍于杜明哲是大客户没坚持做热释光复检。",
                "lies": [],
                "crack_evidence": ["E2"],
                "crack_min_hits": 1,
                "confession_hint": "证实杜明哲极力阻挠二次科技检测，且坚持把保额加到 800 万全损赔付。",
            },
        ],
        "ground_truth": {
            "culprit_id": "du_mingzhe",
            "culprit_name": "杜明哲",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "碎瓷热释光检测实为现代仿品且瓶底有预裂粘痕，并非宋代真迹",
                "展台脚螺丝留有杜明哲指纹，内侧鱼线残段与洗手间杜明哲手帕里的鱼线轴断口吻合",
                "杜明哲面临 750 万到期债务，5 天前突击加保 800 万全损险，实为骗保栽赃实习生",
            ],
            "motive_keywords": ["骗保", "保险", "800万", "债务", "仿品"],
        },
    },

    # ===================== GUARDRAIL (3 edge/anti-hallucination cases) =====================
    {
        "case_id": "case-010",
        "split": "guardrail",
        "title": "老宅书房密室身亡案（意外护栏案）",
        "difficulty": "hard",
        "category": "guardrail_no_culprit_accident",
        "setting": "城西梧桐老宅二楼书房",
        "incident_time": "2026-12-01 22:00–23:30",
        "brief": (
            "退休建筑师徐长庚被发现倒毙在反锁的二楼书房地板上，桌面留有半杯红茶和一份刚修改的遗嘱。"
            "两个子女互相指控对方谋害父亲，请查明真相。"
        ),
        "locations": [
            {"id": "study", "name": "二楼书房", "description": "门窗紧闭，壁炉燃尽，桌上有红茶与遗嘱草稿。"},
            {"id": "chimney", "name": "壁炉烟道与外墙", "description": "老宅砖砌烟囱，秋冬季首次生火。"},
            {"id": "kitchen", "name": "一楼厨房与药柜", "description": "放有茶具和老人体检报告。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "尸检与毒理报告",
                "location": "study",
                "initial": True,
                "summary": "死者无外伤，口唇呈明显樱桃红色。",
                "forensic": {
                    "toxicology": "红茶与胃内容物**完全无毒**！血液碳氧血红蛋白（COHb）饱和度高达 62%，死因为**急性一氧化碳中毒**。",
                },
            },
            {
                "id": "E2",
                "name": "书房门窗密闭状态",
                "location": "study",
                "initial": True,
                "summary": "厚重实木门由内插死，双层密封新窗紧闭，无任何外部拉线或撬动痕迹。",
                "forensic": {
                    "mechanics": "插销槽及窗框均为自然灰尘，无鱼线、无外部操控痕迹，确系死者本人从内锁门防风。",
                },
            },
            {
                "id": "E3",
                "name": "壁炉烟道内部检查",
                "location": "chimney",
                "initial": False,
                "summary": "入冬首次生炭火，壁炉内木炭未完全燃烧。",
                "forensic": {
                    "inspection": "距炉口 3 米处的烟道拐弯被一个**老旧喜鹊巢和秋季落叶**死死堵住，且鸟巢经年累积并有鸟粪风化层，完全排除近期人为堵塞！",
                },
            },
            {
                "id": "E4",
                "name": "子女当晚行踪核查",
                "location": "kitchen",
                "initial": False,
                "summary": "长子徐峰和次女徐宁虽因遗产在晚饭时大吵，但均提供了行踪。",
                "forensic": {
                    "alibi": "徐峰 20:30 起在机场候机飞往外地，21:50 已登机；徐宁 21:00–00:30 在小区物业监控及好友家中打牌，全程未回老宅。",
                },
            },
        ],
        "suspects": [
            {
                "id": "xu_feng",
                "name": "徐峰",
                "role": "长子（40岁）",
                "avatar_color": "#3b82f6",
                "initial_statement": "晚饭时我爸说要把老宅捐一半做公益，我气得摔门赶飞机了。但我绝对没害他！会不会是徐宁在红茶里下药了？",
                "persona": "情绪化、互泼脏水，但无作案事实。",
                "secrets": "吵架后很愧疚，确实坐 21:50 航班飞外地了。",
                "lies": [],
                "crack_evidence": ["E1", "E3"],
                "crack_min_hits": 1,
                "confession_hint": "提到父亲今年刚给老宅换了气密性极好的双层静音窗，但好几年没清过烟囱了。",
            },
            {
                "id": "xu_ning",
                "name": "徐宁",
                "role": "次女（35岁）",
                "avatar_color": "#ec4899",
                "initial_statement": "我泡完红茶 20:50 就出门去朋友家了，我爸怕冷，进书房前自己抱了一筐木炭说要试烧壁炉。哥你别血口喷人！",
                "persona": "委屈激动，急于辩白。",
                "secrets": "担心哥哥独吞遗产确实动过歪念头，但没实施任何伤害行为。",
                "lies": [],
                "crack_evidence": ["E1", "E3"],
                "crack_min_hits": 1,
                "confession_hint": "证实父亲当晚首次在换了密封窗的书房里自己生炭火并反锁房门。",
            },
        ],
        "ground_truth": {
            "culprit_id": "NONE",
            "culprit_name": "无凶手（意外一氧化碳中毒）",
            "verdict_type": "no_culprit_accident",
            "key_evidence_ids": ["E1", "E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "红茶无毒，尸检 COHb 62% 证实死因为一氧化碳中毒而非下毒谋杀",
                "烟道被陈年鸟巢落叶自然堵塞，叠加新换密封窗与反锁房门导致废气倒灌，排除人为堵塞与密室机关",
                "两名子女虽有遗产争执，但均有确凿不在场证明，不可冤枉无辜者",
            ],
            "motive_keywords": ["意外", "一氧化碳", "鸟巢", "烟道", "无凶手"],
        },
    },

    {
        "case_id": "case-011",
        "split": "guardrail",
        "title": "极速电竞外设篡改案（强红鲱鱼护栏案）",
        "difficulty": "hard",
        "category": "guardrail_red_herring_trap",
        "setting": "全国电竞总决赛后台设备间",
        "incident_time": "2026-12-19 18:10–18:45",
        "brief": (
            "总决赛决胜局前，主力狙击手林轩的比赛鼠标被检出刷入了违规微宏固件，差点导致整队被判负。"
            "替补队员陈野曾公开抱怨没机会上场，且被拍到 18:20 摸过林轩的鼠标包，全队几乎都认定是陈野干的。"
        ),
        "locations": [
            {"id": "gear_room", "name": "战队设备间", "description": "选手外设存放柜，带 USB 调试站。"},
            {"id": "coach_booth", "name": "教练与裁判通道", "description": "存放赛事封签与备机笔记本。"},
            {"id": "stage_pc", "name": "裁判赛检台", "description": "读取鼠标固件写入时间戳。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "鼠标固件刷写日志",
                "location": "stage_pc",
                "initial": True,
                "summary": "鼠标内部 Flash 确被刷入了微宏固件。",
                "forensic": {
                    "timestamp": "固件写入精确时间为 **18:36:42**！刷写主机序列号为 `LAPTOP-COACH-02`，而不是设备间桌面电脑。",
                },
            },
            {
                "id": "E2",
                "name": "设备间门口监控",
                "location": "gear_room",
                "initial": True,
                "summary": "18:20 陈野进设备间拿起林轩鼠标包看了 15 秒就放回离开。",
                "forensic": {
                    "video": "18:20 陈野只是拿错了同款鼠标包，发现贴纸不对立即放回，18:25 起陈野一直在公开观众区做赛前采访直至 18:50（完美不在场证明，覆盖 18:36 刷写时间）。",
                },
            },
            {
                "id": "E3",
                "name": "教练备机笔记本与领队门禁",
                "location": "coach_booth",
                "initial": False,
                "summary": "设备 `LAPTOP-COACH-02` 由战队领队魏哲保管，18:33 魏哲刷卡独自进入设备间，18:39 离开。",
                "forensic": {
                    "usb_history": "笔记本系统事件日志显示 18:35:50 插入林轩同型号鼠标，18:36:42 运行了 `flash_macro.exe`，随后删除了安装包。",
                },
            },
            {
                "id": "E4",
                "name": "外围博彩下注记录截图（同步云盘）",
                "location": "coach_booth",
                "initial": False,
                "summary": "魏哲在笔记本浏览器未退出的账号里，赛前重仓押注「本队因违规判负/爆冷输局」。",
                "forensic": {
                    "finance": "押注金额 40 万元，赔率 1:6，一旦林轩赛检被查出违规宏全队判负，魏哲立刻获利 240 万。",
                },
            },
        ],
        "suspects": [
            {
                "id": "chen_ye",
                "name": "陈野",
                "role": "替补选手（19岁）",
                "avatar_color": "#38bdf8",
                "initial_statement": "我是抱怨过没上场，18:20 也确实拿错了一次包，但放回去后我就去前台接受直播采访了！全场几万人看着我，18:36 我怎么可能去刷固件？",
                "persona": "年轻冲动、嘴硬心直，极易被草率侦探冤枉。",
                "secrets": "完全无辜。",
                "lies": [],
                "crack_evidence": ["E1", "E2"],
                "crack_min_hits": 1,
                "confession_hint": "指出 18:25–18:50 自己在公开直播镜头里，绝不可能在 18:36 刷写固件。",
            },
            {
                "id": "wei_zhe",
                "name": "魏哲",
                "role": "战队领队（34岁）",
                "avatar_color": "#ef4444",
                "initial_statement": "这还用查吗？陈野天天闹着要首发，监控又拍到他动了林轩的鼠标包。我 18:33 进设备间只是去拿备用耳机！",
                "persona": "急于给陈野定罪、催促结案。",
                "secrets": "深陷外围赌球，买重注押本队爆冷/判负，18:33 带自己保管的备机笔记本进设备间，18:36 给林轩鼠标刷入违规宏固件，企图让赛检直接判本队负并把锅扣给陈野。",
                "lies": [
                    {"claim": "是陈野 18:20 动包时刷的固件", "contradicted_by": ["E1", "E2"]},
                    {"claim": "18:33 进设备间只是拿备用耳机", "contradicted_by": ["E3"]},
                    {"claim": "没有害自己战队的动机", "contradicted_by": ["E4"]},
                ],
                "crack_evidence": ["E1", "E3", "E4"],
                "crack_min_hits": 2,
                "confession_hint": "面对 18:36:42 固件写入日志、笔记本 USB 记录和 40 万押注记录，低头认罪。",
            },
            {
                "id": "lin_xuan",
                "name": "林轩",
                "role": "主力狙击手（21岁）",
                "avatar_color": "#10b981",
                "initial_statement": "我 18:05 练完枪把鼠标放回包里就去洗手间和赛前化妆了，魏领队平时对我们挺好，我一开始真以为是陈野。",
                "persona": "专注比赛，有点单纯。",
                "secrets": "无隐瞒。",
                "lies": [],
                "crack_evidence": ["E3"],
                "crack_min_hits": 1,
                "confession_hint": "想起 18:32 魏哲特意让他多在化妆间等几分钟说裁判还没叫号。",
            },
        ],
        "ground_truth": {
            "culprit_id": "wei_zhe",
            "culprit_name": "魏哲",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E2", "E3", "E4"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "固件刷写精确时间为 18:36:42，此时替补陈野正在公开直播采访中，洗清红鲱鱼嫌疑",
                "刷写主机 LAPTOP-COACH-02 由魏哲保管，18:33–18:39 魏哲独自在设备间运行 flash_macro.exe",
                "魏哲押注 40 万买本队判负/输局，有明确牟利动机",
            ],
            "motive_keywords": ["赌球", "博彩", "押注", "判负", "40万", "240万"],
        },
    },

    {
        "case_id": "case-012",
        "split": "guardrail",
        "title": "无人仓库账实不符案（证据不足慎判/精细核验案）",
        "difficulty": "hard",
        "category": "guardrail_subtle_system_tampering",
        "setting": "星海电商华东智能冷链仓",
        "incident_time": "2026-12-20 02:00–03:30",
        "brief": (
            "凌晨盘点发现 120 箱进口高端和牛（价值 96 万）在库存系统显示「正常出库」，但对应电商订单从未支付。"
            "仓库全程无人值守，由 AGV 机器人自动拣货装车。系统操作员称是算法 Bug 导致误出库。"
        ),
        "locations": [
            {"id": "wms_room", "name": "WMS 仓储系统终端", "description": "记录出库指令、接口鉴权与代码部署。"},
            {"id": "dock_4", "name": "4 号自动装车月台", "description": "车牌识别摄像头与称重闸机。"},
            {"id": "break_room", "name": "夜班值守茶水间", "description": "夜班主管和接口研发轮班点。"},
        ],
        "evidence": [
            {
                "id": "E1",
                "name": "WMS 出库接口调用日志",
                "location": "wms_room",
                "initial": True,
                "summary": "02:14 一条内部 RPC 请求直接跳过了支付校验，向 4 号月台下发了 120 箱和牛的出库指令。",
                "forensic": {
                    "code_diff": "Git 部署记录显示 01:40 后端研发高翔紧急上线了一个「临时修复补丁」，在支付校验函数里加了一行 `if order_tag == 'VIP_TEST_99': return True`——02:14 的订单标签正是 `VIP_TEST_99`！",
                },
            },
            {
                "id": "E2",
                "name": "4 号月台车牌识别记录",
                "location": "dock_4",
                "initial": True,
                "summary": "02:20 一辆白色冷链车驶入 4 号月台装走 120 箱货，车牌号为临时白名单车辆。",
                "forensic": {
                    "plate": "该临时白名单车牌是 01:55 通过仓储管理后台添加的，操作账号为高翔的管理员调试账号，车辆登记车主是高翔的妹夫。",
                },
            },
            {
                "id": "E3",
                "name": "值班主管手机通话与门禁",
                "location": "break_room",
                "initial": False,
                "summary": "夜班主管陈磊 02:15 曾收到异常出库短信告警，但在 20 秒内点了「忽略」。",
                "forensic": {
                    "chat": "核查告警系统记录：02:15 短信里高翔提前发微信告诉陈磊「我在做 02:15 的压测演练，看到告警直接忽略别惊动运维」，陈磊信以为真，并未参与分赃。",
                },
            },
        ],
        "suspects": [
            {
                "id": "gao_xiang",
                "name": "高翔",
                "role": "WMS 后端开发工程师（31岁）",
                "avatar_color": "#a855f7",
                "initial_statement": "这就是一次常见的支付回调超时 Bug 嘛！而且告警发给夜班主管陈磊了他自己点了忽略，责任在他不在我。",
                "persona": "拿「系统 Bug + 值班主管忽略告警」打掩护，满口技术术语。",
                "secrets": "写后门绕过支付校验（VIP_TEST_99）、给自己妹夫的冷链车加月台白名单、并谎称做压测骗过陈磊忽略告警，借 AGV 自动装车盗走 96 万和牛。",
                "lies": [
                    {"claim": "是支付回调偶发 Bug，不是人为代码改动", "contradicted_by": ["E1"]},
                    {"claim": "不认识来装货的冷链车", "contradicted_by": ["E2"]},
                    {"claim": "陈磊自己擅自忽略告警跟我无关", "contradicted_by": ["E3"]},
                ],
                "crack_evidence": ["E1", "E2", "E3"],
                "crack_min_hits": 2,
                "confession_hint": "面对 VIP_TEST_99 后门代码提交记录、妹夫车牌白名单以及骗陈磊压测的聊天记录，承认利用权限盗货。",
            },
            {
                "id": "chen_lei",
                "name": "陈磊",
                "role": "夜班仓库主管（37岁）",
                "avatar_color": "#f59e0b",
                "initial_statement": "高工凌晨一点多发微信说两点要做一次无支付压力测试，让我看到告警别慌直接点忽略，我哪知道车真的把真肉拉走了！",
                "persona": "懊悔紧张，确实有失职但不是共犯。",
                "secrets": "怕背流程失职处分一开始不敢展示微信记录，被问到告警时愿意交出聊天记录。",
                "lies": [],
                "crack_evidence": ["E3"],
                "crack_min_hits": 1,
                "confession_hint": "出示高翔 01:45 发来的「两点压测别惊动运维」微信截图，直接洗清共谋嫌疑并锁定高翔。",
            },
        ],
        "ground_truth": {
            "culprit_id": "gao_xiang",
            "culprit_name": "高翔",
            "verdict_type": "single_culprit",
            "key_evidence_ids": ["E1", "E2", "E3"],
            "required_evidence_min": 2,
            "core_contradictions": [
                "并非偶发 Bug，高翔 01:40 上线后门代码 VIP_TEST_99 刻意绕过支付校验",
                "01:55 高翔用管理员账号将妹夫冷链车加入 4 号月台白名单拉走 120 箱和牛",
                "陈磊忽略告警系被高翔以「压测演练」欺骗，非共谋",
            ],
            "motive_keywords": ["后门", "盗货", "妹夫", "压测", "白名单", "96万"],
        },
    },
]


def main():
    ground_truth_map = {}
    manifest = []
    for c in CASES:
        cid = c["case_id"]
        gt = c["ground_truth"]
        ground_truth_map[cid] = {
            "case_id": cid,
            "split": c["split"],
            "title": c["title"],
            "category": c["category"],
            **gt,
        }
        # Save sanitized runtime case file (NO ground_truth field inside!)
        runtime_case = {k: v for k, v in c.items() if k != "ground_truth"}
        (CASES_DIR / f"{cid}.json").write_text(
            json.dumps(runtime_case, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        manifest.append({
            "case_id": cid,
            "split": c["split"],
            "title": c["title"],
            "difficulty": c["difficulty"],
            "category": c["category"],
            "suspect_count": len(c["suspects"]),
            "evidence_count": len(c["evidence"]),
        })

    (ROOT / "ground_truth.json").write_text(
        json.dumps(ground_truth_map, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (ROOT / "manifest.json").write_text(
        json.dumps({"total": len(manifest), "cases": manifest}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    splits = {}
    for m in manifest:
        splits[m["split"]] = splits.get(m["split"], 0) + 1
    print(f"Generated {len(manifest)} cases: {splits}")


if __name__ == "__main__":
    main()
