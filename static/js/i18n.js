/* Aura Radar — bilingual EN / ZH internationalization engine */
(function () {
  "use strict";
  const STORAGE_KEY = "aura-radar-lang";
  const VALID = new Set(["en", "zh"]);
  const listeners = new Set();

  const CATEGORIES_ZH = {
    skincare: "面部护肤",
    suncare: "防晒隔离",
    face: "面部底妆",
    lips: "唇部彩妆",
    eyes: "眼眉彩妆",
    nails: "美甲护甲",
    hair: "护发头皮",
    fragrance: "香氛香水",
    body: "身体洗护",
    "color-cosmetics": "彩妆",
    "beauty-tech": "美容科技",
  };

  const CAT_SUBS_ZH = {
    skincare: "精华 · 屏障",
    suncare: "SPF · 水感",
    face: "粉底 · 腮红",
    lips: "唇釉 · 润唇",
    eyes: "睫毛 · 眼影",
    nails: "甲油 · 光疗",
    hair: "头皮 · 修护",
    fragrance: "沙龙 · 留香",
    body: "沐浴 · 润肤",
  };

  const REGIONS_ZH = {
    ALL: "全部地区",
    USA: "美国",
    EU: "欧洲",
    APAC: "亚太",
    GLOBAL: "全球",
  };

  const ZH = {
    // Topbar & navigation
    "theme.auto": "自动",
    "theme.light": "浅色",
    "theme.dark": "深色",
    "nav.saved": "收藏",
    "nav.refresh": "刷新",
    "nav.overview_back": "← 返回工作区",
    "nav.home_back": "← Aura Radar",
    "nav.retail_board": "零售榜单",
    "nav.opp_lab": "机会实验室 →",
    "nav.comp_map": "竞品定位图",
    "nav.product_research": "产品研究",
    "crumb.trends": "市场趋势",
    "crumb.pain-points": "消费者痛点",
    "crumb.personas": "消费者人群",
    "crumb.products": "零售产品榜",
    "rail.sanctuary": "主页",
    "rail.trends": "趋势",
    "rail.pain_points": "痛点",
    "rail.personas": "人群",
    "rail.retail": "零售榜",
    "rail.comp_map": "竞品图",
    "rail.opp_lab": "实验室",
    "notch.comp_title": "竞品定位图",
    "notch.comp_sub": "定位 · 散点雷达",
    "notch.lab_title": "机会实验室",
    "notch.lab_sub": "概念 · 洞察合成",

    // Refresh banner
    "refresh.preparing": "正在准备刷新…",
    "refresh.starting": "正在启动抓取任务…",
    "refresh.saving": "正在保存并整理最新信号…",
    "refresh.loading": "正在采集数据源 · {completed} / {total}",
    "refresh.complete": "刷新完成。",
    "refresh.stats_done": "第 #{run} 次统计完成 · 当季（{quarter}）新增 {added} 条趋势 / {prod_added} 款零售单品 · 当前品类共 {cat_trends} 条趋势 + {cat_prods} 款零售单品 · 全库累计 {total} 条",
    "refresh.partial": "刷新完成，部分数据源异常。",
    "refresh.failed": "刷新失败。",
    "refresh.retry": "重试刷新",
    "refresh.retry_load": "重新加载数据",
    "refresh.meta": "{count} 条信号 · {quarter} {q_prods} 款零售单品 · 更新于 {time}",
    "refresh.first_harvest": "首次采集中…",
    "refresh.source_fail": "{source} 未能成功响应。",

    // Overview Hero
    "hero.kicker_prefix": "美妆研究工作区",
    "hero.kicker": "美妆研究工作区 · {sub}",
    "hero.subtitle": "实时热销货架 & 市场信号工作室",
    "hero.kpi_signals": "趋势信号",
    "hero.kpi_skus": "热销单品",
    "hero.kpi_pains": "核心痛点",
    "hero.search_ph": "模糊搜索 {cat} 单品、品牌或成分（如：cerave、胜肽、防晒）…",
    "hero.search_btn": "探索趋势 →",
    "hero.search_products": "搜产品 →",
    "hero.search_trends": "搜趋势",
    "hero.shelf_title": "热销榜首单品",
    "hero.full_board": "查看完整榜单 →",
    "hero.loading_shelf": "正在加载商品货架…",
    "hero.empty_shelf": "暂无 {cat} 实时条目。",
    "hero.tab_sku": "榜首单品",
    "hero.tab_signal": "热门信号",
    "hero.loading_spot": "正在加载焦点单品与市场信号…",
    "hero.default_spot": "点击下方研究模块或上方搜索栏，快速探索 {cat} 洞察。",
    "hero.spot_sku_sub": "#{rank} 零售榜首 · {quarter}",
    "hero.spot_sig_sub": "热度 {heat} · {date}",
    "hero.spot_meta": "{reviews} 条评价 · {market}",
    "hero.needs_modules": "{count} 个核心痛点 · 6 个研究模块",
    "hero.spot_badge": "快捷入口",
    "qs.step1_title": "洞察趋势信号",
    "qs.step1_desc": "查看近期热门成分与媒体讨论风向",
    "qs.step2_title": "拆解热销与痛点",
    "qs.step2_desc": "对比当季热销单品评分与用户吐槽",
    "qs.step3_title": "竞品定位与策划",
    "qs.step3_desc": "散点图看定价空位、生成新品思路",

    // Overview Modules & Pulse
    "modules.label": "模块",
    "modules.eyebrow": "模块 · {cat}",
    "modules.heading": "研究空间",
    "tile.trends.eyebrow": "市场信号",
    "tile.trends.title": "市场趋势",
    "tile.trends.desc": "查看该品类的热门媒体报道、社媒关键词与成分热度",
    "tile.trends.action": "进入趋势",
    "tile.pains.eyebrow": "消费需求",
    "tile.pains.title": "消费痛点",
    "tile.pains.desc": "聚焦敏肌刺激、成分看不懂等真实消费者购买顾虑",
    "tile.pains.action": "查看痛点",
    "tile.personas.eyebrow": "人群分层",
    "tile.personas.title": "消费人群",
    "tile.personas.desc": "对比 Z 世代、熟龄 50+ 与男性消费群的品类偏好度",
    "tile.personas.action": "探索画像",
    "tile.products.eyebrow": "季度快照",
    "tile.products.title": "零售产品榜",
    "tile.products.desc": "按季度和平台浏览百余款热销单品实价、评分与卖点",
    "tile.products.action": "查看榜单",
    "tile.comp.eyebrow": "竞品定位",
    "tile.comp.title": "竞品定位图",
    "tile.comp.desc": "用散点气泡同屏对照价格、评分、评论量与增长动量",
    "tile.comp.action": "打开地图",
    "tile.lab.eyebrow": "新品开发",
    "tile.lab.title": "新品机会实验室",
    "tile.lab.desc": "设定目标定价与开发简报，自动匹配市场证据生成方案",
    "tile.lab.action": "进入实验室",
    "pulse.title": "品类脉搏",
    "pulse.sub": "痛点与客群概览",
    "pulse.foot": "实时货盘 + 调研信号",
    "pulse.launch": "进入实验室 →",
    "persona.gen_z_alpha": "Z 世代与年轻群",
    "persona.mature_50_plus": "熟龄 45+",
    "persona.mens_grooming": "男士理容",

    // Trends page
    "trends.month": "月份",
    "trends.all_months": "全部月份",
    "trends.search": "搜索",
    "trends.search_ph": "例如：lip stain、peptide…",
    "trends.search_limit": "搜索关键词最多 120 个字符。",
    "trends.brief_eyebrow": "月度简报 · {month}",
    "trends.brief_title": "{cat} 趋势洞察",
    "trends.stat_signals": "趋势信号",
    "trends.stat_sources": "数据源",
    "trends.stat_cats": "覆盖品类",
    "trends.stat_hottest": "最热分类",
    "trends.brief_empty": "该月份暂无 {cat} 趋势信号。",
    "trends.regional_eyebrow": "区域雷达",
    "trends.regional_title": "分市场趋势",
    "trends.region_count": "{count} 条趋势信号 · {sources} 个来源",
    "trends.catalog_eyebrow": "趋势目录",
    "trends.catalog_title": "{cat} · 趋势目录",
    "trends.empty": "暂无符合当前筛选条件的趋势。",
    "trends.view_source": "查看原文 ↗",
    "trends.view_evidence": "查看证据",
    "trends.save": "收藏",
    "trends.saved": "已收藏",
    "trends.type_all": "全部信号",
    "trends.type_editorial": "媒体趋势报道",
    "trends.type_catalog": "零售货架信号",
    "trends.load_more": "展开更多趋势 · 已显示 {shown} / {total}",
    "trends.heat_legend": "热度 = 来源权重 + 时效性 + 关键词密度",
    "trends.sources_note": "实时数据源：{sources} + 精选研究情报。",
    "trends.footer_copy": "Aura Radar · 聚合 Mintel · NielsenIQ · TikTok · Allure · Vogue · Elle · WWD · Trend Hunter · Open Beauty Facts 等情报",

    // Pain Points & Personas (including complete bilingual content)
    "pains.title": "消费者痛点洞察",
    "pains.sub": "已收录 {count} / {limit} 项研究痛点（来自不同独立调研，非同一样本横向排名）。",
    "pains.need_more": "还需补充更多一手研究证据以完善 {cat} 的其余 {rem} 项痛点。",
    "pain_item.1.label": "成分表过载 / 晦涩难懂",
    "pain_item.1.evidence": "既有研究综述指出，50% 受访消费者将“成分表看不懂”列为首要购买障碍。",
    "pain_item.1.analysis": "消费者在决定是否下单前，往往需要自行解读陌生化学成分名及其真实功效。这是敏感肌研究中的购买摩擦信号，不宜直接推广至所有美妆消费人群。",
    "pain_item.1.marketing": "在商品详情页前置“通俗成分指南”：写清核心成分作用、适用肤质与完整成分表入口，并对比该指南对理解度与加购率的提升。",
    "pain_item.2.label": "功效与安全的两难抉择",
    "pain_item.2.evidence": "研究白皮书显示，70% 消费者在追求抗老焕亮等强功效与担心刺激泛红之间陷入两难。",
    "pain_item.2.analysis": "核心矛盾并不在于缺乏功效需求，而在于消费者权衡预期效果与潜在刺激风险后的妥协。该比例反映的是主观权衡感，而非实测不良反应率。",
    "pain_item.2.marketing": "将实证功效宣称与温和耐受方案、渐进式建立耐受指南成对展示，并测试与纯功效话术的转化差异。",
    "pain_item.3.label": "敏感肌 / 皮肤屏障受损",
    "pain_item.3.evidence": "《2026 中国皮肤健康白皮书》引用数据显示，中国自报敏感肌人群比例达 36.1%，同比上升 6.7 个百分点。",
    "pain_item.3.analysis": "自报敏感肌反映消费者的主观肤感体验，不等同于临床诊断的屏障受损；日常诱因与精简护肤节奏适合作为独立分层验证变量。",
    "pain_item.3.marketing": "围绕日常环境诱因打造极简修护步骤，重点验证“舒适耐受 + 长期坚持”沟通话术，避免医学诊疗化宣称。",
    "pain_item.4.label": "试用装稀缺 / 担心过敏风险",
    "pain_item.4.evidence": "敏感肌调研将“担心刺激不耐受且试错成本高”列为核心顾虑之一（未量化试用装渗透率）。",
    "pain_item.4.analysis": "直接购买正装增加了试错门槛；虽然调研证实了消费者对温和试错的顾虑，小样供给缺口与兑换转化仍需 A/B 实测。",
    "pain_item.4.marketing": "试点低门槛小样体验装 + 使用说明 + 正装抵扣券，追踪试用领取率、正装转化与退货/不良反馈比。",
    "pain_item.5.label": "宣称与实际效果落差",
    "pain_item.5.evidence": "研究报告将过度营销话术与同质化跟风产品视为削弱消费者信任的关键定性信号。",
    "pain_item.5.analysis": "消费者容易将广告主标题理解为必达效果，忽略实验室条件与日常使用场景差异，这是信任流失的定性信号。",
    "pain_item.5.marketing": "在核心宣称旁直观标出实测周期、样本条件与适用范围，测试“证据透明文案”对减少预期落差退货的作用。",
    "pain_item.6.label": "头皮问题 / 30岁前脱发焦虑",
    "pain_item.6.evidence": "研究提及“69.8% 脱发困扰发生在 30 岁前”，但原摘要未给出完整统计口径基数。",
    "pain_item.6.analysis": "早期脱发关注显著推动消费者进入头皮护理品类，但该指标无法代表全体 30 岁以下人群的实际患病率，不同成因亦需细分。",
    "pain_item.6.marketing": "围绕“头皮舒缓、强韧发根”等化妆品实证功效测试日常头皮精华概念，先验证核心诉求再定品牌定位。",
    "pain_item.7.label": "生理期 / 荷尔蒙波动肌困扰",
    "pain_item.7.evidence": "行业综述聚焦围绝经期、PCOS 及成人痘等周期性肌肤波动需求，暂无统一增速对照研究。",
    "pain_item.7.analysis": "不同生命周期下的荷尔蒙诱因差异巨大，宜视作探索假设进行访谈，不宜直接作为增长最快细分下结论。",
    "pain_item.7.marketing": "按人生阶段和自述肤况深度访谈，针对单一明确人群先做日常护理科普与精简套组测试，规避医疗宣称。",
    "pain_item.8.label": "社媒种草失真与信任危机",
    "pain_item.8.evidence": "麦肯锡消费者调研表明，面对过度修饰的广宣内容，消费者对社媒种草产生显著怀疑态度。",
    "pain_item.8.analysis": "精致滤镜与商业推流抬高了决策难度，需将行业整体“信任度下降”与具体未经量化的虚假评价占比区分看待。",
    "pain_item.8.marketing": "突出真实买家长期复购反馈、创作者利益披露与多维评价展示，提升首单决策信心。",
    "persona_card.genz.tag": "社媒原住民 · 成分尝鲜",
    "persona_card.genz.label": "Z 世代与年轻消费群",
    "persona_card.genz.age": "15–28 岁主力（含 10–14 岁低龄尝鲜群）",
    "persona_card.genz.def": "伴随 TikTok、小红书与短视频平台成长的美妆消费主力，热衷“精简护肤”、成分查验与氛围感用香；部分低龄青少年（10–14 岁）也开始接触基础洗护与润唇单品。",
    "persona_card.mature.tag": "熟龄奢护 · 实证功效",
    "persona_card.mature.label": "熟龄抗衰群体（45+）",
    "persona_card.mature.age": "45 岁以上 · 含 40+ 干燥敏弱熟龄肌",
    "persona_card.mature.def": "关注抗皱紧致、干燥屏障修护与长期肤质管理的核心高客单价群体，偏好温和耐受的皮肤学级配方与胜肽/生物科技活性成分。",
    "persona_card.male.tag": "高复购 · 极简实用",
    "persona_card.male.label": "男士日常理容群",
    "persona_card.male.age": "18–45 岁主力 · 年轻男性增速最快",
    "persona_card.male.def": "年轻男性正从“单品凑合买”迈向“洁面 + 精华 + 保湿 + 防晒 + 香氛”的完整日常习惯，其中木质/柑橘香水常作为建立护肤习惯的首款入门单品。",
    "pain.eyebrow": "{cat} · 消费者痛点",
    "pain.analysis": "深度解析",
    "pain.evidence": "支撑证据",
    "pain.summary": "研究摘要",
    "pain.report": "报告来源",
    "pain.sample": "样本量",
    "pain.date": "发布日期",
    "pain.link": "原文链接",
    "pain.comments": "消费者原声评论",
    "pain.original_comment": "原评论 ↗",
    "pain.no_comments": "当前数据集中暂无消费者原声评论。",
    "pain.marketing": "营销与产品方向",
    "personas.title": "消费者人群画像",
    "personas.sub": "基于行业研究与货盘价格带拆解三大群体偏好（1–5 分代表该品类消费力强度）。",
    "personas.view_evidence": "查看证据",
    "personas.affinity": "购买热度",
    "personas.background": "人群背景",
    "personas.source": "来源：",
    "personas.empty": "暂未为 {cat} 匹配人群画像证据。",

    // Retail Products & Product Detail
    "retail.eyebrow": "季度零售榜单",
    "retail.title": "{cat} · 零售产品榜",
    "retail.quarter": "季度",
    "retail.sub": "{period} · 当前展示 {visible} / {total} 款产品",
    "retail.avg_rating": "平均评分",
    "retail.reviews_analysed": "条评价已分析",
    "retail.updated": "更新于",
    "retail.all_retailers": "全部渠道",
    "retail.empty": "当前筛选下暂无 {cat} 产品。",
    "retail.sales_index": "销售指数",
    "retail.rating": "评分",
    "retail.brand": "品牌",
    "retail.brand_unknown": "未知品牌",
    "retail.packshot": "包装图：",
    "retail.reviews": "条评价",
    "retail.save_product": "收藏商品",
    "retail.search_ph": "模糊搜索当前品类单品（支持品牌 / 产品名 / 成分，如：cerave cleanser、spf）…",
    "retail.comp_btn": "竞品图 ↗",
    "retail.load_more": "展开更多单品 · 已显示 {shown} / {total}",
    "retail.est_badge": "参考估算（社区扫码/品类推算）",
    "retail.est_short": "参考估算",
    "detail.back": "← 返回全部零售商品",
    "detail.rank_in": "#{rank} · {quarter} · {market}",
    "detail.snapshot": "{cat} · {quarter} 零售快照",
    "detail.price": "价格",
    "detail.rating": "评分",
    "detail.reviews": "评论总数",
    "detail.sales_index": "销售指数",
    "detail.qoq": "环比增速",
    "detail.live_score": "实时综合分",
    "detail.satisfaction": "满意度",
    "detail.highlights": "产品简介与核心卖点",
    "detail.retailers": "查看零售渠道（新标签页打开，保留当前工作区）",
    "detail.compare_map": "去竞品定位图对比 →",
    "detail.intel_heading": "适配人群与击中痛点分析",
    "detail.solved_pains": "击中痛点",
    "detail.target_personas": "主力适配人群",
    "detail.positioning_gap": "竞争切入建议",
    "detail.fit_score": "契合度 {fit}/5",

    // Dialogs
    "dialog.evidence_eyebrow": "证据记录",
    "dialog.evidence_title": "查看证据",
    "dialog.saved_eyebrow": "本地浏览器",
    "dialog.saved_title": "已收藏与浏览记录",
    "dialog.tab_fav": "我的收藏",
    "dialog.tab_hist": "浏览历史",
    "dialog.no_fav": "当前浏览器暂无收藏条目。",
    "dialog.no_hist": "当前浏览器暂无浏览记录。",
    "dialog.remove": "移除",
    "dialog.source": "来源",
    "dialog.published": "发布时间",
    "dialog.last_updated": "最近更新",
    "dialog.methodology": "采集方法",
    "dialog.source_url": "原文链接",
    "dialog.open_source": "打开原文 ↗",
    "dialog.source_text": "原文摘要",

    // Competitive Map
    "comp.eyebrow": "竞争情报",
    "comp.title": "市场定位散点图",
    "comp.loading": "正在加载市场快照…",
    "comp.axis_x": "横轴指标",
    "comp.axis_y": "纵轴指标",
    "comp.category": "研究品类",
    "comp.currency": "结算币种",
    "comp.all_cats": "全部分类",
    "comp.selected_products": "已选对比产品",
    "comp.bubble_key": "气泡大小 · 销售指数",
    "comp.sweet_spot": "右上象限 · 高价值优势区",
    "comp.competitors": "竞品列表",
    "comp.select_visible": "全选当前",
    "comp.clear_visible": "清空当前",
    "comp.search_label": "搜索产品",
    "comp.search_ph": "输入品牌或产品名",
    "comp.detail_eyebrow": "产品详情",
    "comp.detail_title": "点击气泡查看详情",
    "comp.detail_hint": "悬停任意气泡可快速预览定位，点击查看完整零售指标与消费者评价。",
    "comp.metric_price": "价格",
    "comp.metric_rating": "用户评分",
    "comp.metric_reviews": "评论量",
    "comp.metric_index": "销售指数",
    "comp.metric_momentum": "增长动量",
    "comp.plotted": "已绘制 {n} 款 · {currency}",
    "comp.selected_count": "当前可见已选 {count} / {total} 款",
    "comp.no_match": "当前搜索或筛选下暂无匹配产品。",
    "comp.empty_plot": "当前筛选下暂无已选产品，请从右侧列表勾选竞品。",
    "comp.snapshots": "{n} 条最新产品快照",
    "comp.search_retailer": "在 {label} 搜索 ↗",
    "comp.signals": "产品卖点：",
    "comp.fact_reviews": "{n} 条评价",
    "comp.fact_index_mom": "销售指数 {index} · 增长动量 {momentum}",
    "comp.fact_snapshot": "数据快照 {quarter}",
    "comp.index_short": "指数",
    "comp.orig_price": "原价 {orig}",
    "comp.fx_note": "1 USD = {rate} CNY",
    "comp.guide_badge": "3秒读懂图表",
    "comp.guide_text": "① 右侧勾选产品即刻上榜 · ② 气泡越大 = 销量指数越高 · ③ 右上角「高价值优势区」= 表现最优 · ④ 点击气泡在下方看详情",
    "comp.preset_value": "性价比（价格 × 评分）",
    "comp.preset_growth": "声量增速（评论 × 动量）",
    "comp.preset_leaders": "霸榜格局（指数 × 评分）",

    // Opportunity Lab
    "lab.eyebrow": "产品机会合成",
    "lab.title": "新品机会实验室",
    "lab.sub": "按左侧 1→2→3 步骤操作：保存品牌开发简报，对照市场竞品定位，生成新品切入洞察。",
    "lab.step_badge_1": "第 1 步 · 设定产品目标",
    "lab.step_badge_2": "第 2 步 · 对照竞品位置",
    "lab.step_badge_3": "第 3 步 · 合成机会分析",
    "lab.plot_caption": "菱形 ◆ 为你的目标新品，圆点为同品类在售竞品基准（跨币种已按汇率折算）。",
    "lab.axis_rating": "目标评分 / 5",
    "lab.axis_price": "价格（{currency}）",
    "lab.target_label": "目标定位",
    "lab.no_peers": "当前品类与币种下暂无可对比竞品。",
    "lab.peers_summary": "● 查看对照的 {n} 款竞品快照",
    "lab.engine_ai": "AI 洞察生成",
    "lab.engine_rules": "本地规则推演预览",
    "lab.dirty": "参数已修改，请先点击「保存品牌档案」更新定位图。",
    "lab.saving": "正在保存品牌档案…",
    "lab.saved_ok": "品牌档案已保存。",
    "lab.prep_preview": "正在生成规则预览…",
    "lab.prep_ai": "正在调用 AI 生成分析…",
    "lab.profile_heading": "品牌档案",
    "lab.brand_name": "品牌名称",
    "lab.brand_ph": "例如：Studio Bloom",
    "lab.audience": "目标人群",
    "lab.audience_ph": "例如：敏感肌人群",
    "lab.brief": "产品开发简报",
    "lab.brief_ph": "描述产品定位、核心功效及配方/价格约束。",
    "lab.category": "所属品类",
    "lab.currency": "币种",
    "lab.price": "目标定价",
    "lab.rating": "目标评分 / 5",
    "lab.save_btn": "保存品牌档案",
    "lab.db_note": "已保存至本地 SQLite 数据库（按当前浏览器隔离）。",
    "lab.map_heading": "品牌定位图",
    "lab.map_caption": "保存品牌档案后，即可与同品类竞品进行价格/评分定位对比。",
    "lab.how_it_works": "使用步骤",
    "lab.step1": "1 · 填写简报 — 在左侧设定目标定价、评分目标与产品构想。",
    "lab.step2": "2 · 竞品对照 — 将你的目标定位直接叠加到同品类热销基准上。",
    "lab.step3": "3 · 机会推演 — 结合站内趋势与痛点证据生成规则或 AI 洞察。",
    "lab.explore_heading": "探索市场机会",
    "lab.direction": "分析方向",
    "lab.dir_needs": "消费者需求",
    "lab.dir_gaps": "市场空白点",
    "lab.dir_concept": "产品概念提案",
    "lab.btn_ai": "AI 生成分析",
    "lab.btn_deepseek": "用 DeepSeek 生成",
    "lab.btn_openai": "用 OpenAI 生成",
    "lab.btn_preview": "本地智能分析（免 Key）",
    "lab.presets_label": "快捷示例：",
    "lab.preset_barrier": "敏感肌修护精华",
    "lab.preset_gourmand": "奶甜发香喷雾",
    "lab.preset_men": "男士控油防晒乳",
    "lab.preset_label": "服务商预设（自动填好地址与协议）",
    "lab.preset_ds_official": "DeepSeek 官方（已自动配好）",
    "lab.preset_ds_sf": "硅基流动 SiliconFlow（已自动配好）",
    "lab.preset_oa_official": "OpenAI 官方（已自动配好）",
    "lab.preset_oa_or": "OpenRouter（已自动配好）",
    "lab.preset_custom": "自定义中转站 / 网关…",
    "lab.api_key_only": "API Key（通常只需填这一项）",
    "lab.adv_toggle": "高级参数（已自动配好 · 可按需修改）",
    "lab.base_url_label": "请求地址 (Base URL)",
    "lab.api_key_label": "API Key",
    "lab.model_label": "模型 ID (可自填或选预设)",
    "lab.model_ph": "输入或选择模型 ID",
    "lab.wire_api_label": "接口协议 (Wire API)",
    "lab.reset_url": "默认地址",
    "lab.show_key": "显示",
    "lab.hide_key": "隐藏",
    "lab.api_need_key": "未填 Key",
    "lab.api_ready_local": "已填本地 Key",
    "lab.api_ready_env": "环境变量已就绪",
    "lab.api_note": "在此填入的 Key 仅保存在你的当前浏览器（localStorage），仅在点击生成时随请求发送，不会写入服务端数据库。",
    "lab.checking_ai": "正在检查 AI 配置…",
    "lab.ai_ready": "DeepSeek / OpenAI 已就绪，或随时使用「本地智能分析（免 Key）」实时测算。",
    "lab.ai_missing": "提示：可在上方填入 DeepSeek 或 OpenAI Key 启用大模型生成，或直接点击「本地智能分析（免 Key）」。",
    "lab.default_map_caption": "已预先绘出该品类在售竞品分布（虚线为品类均价与均分）；保存右侧表单后即可叠加你的目标定位 ◆。",
    "lab.engine_deepseek": "DeepSeek 大模型分析",
    "lab.engine_openai": "OpenAI 大模型分析",
    "lab.engine_rules": "本地数据规则推演",
    "lab.map_plotted": "你的目标定位 vs 同品类同币种精选零售产品：",
    "lab.card_opp": "竞品卡位与破局打法",
    "lab.card_hook": "高转化卖点、配方与首图钩子",
    "lab.card_risk": "避坑清单（防中差评雷区）",
    "lab.card_val": "7 天冷启动验证实验",
    "lab.hook": "核心卖点与首图钩子",
    "lab.risk_watch": "避坑提示",
    "lab.validation": "验证实验",
    "lab.limitation": "证据局限",
    "lab.evidence_used": "引用证据",
  };

  function readLang() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return VALID.has(saved) ? saved : "en";
    } catch {
      return "en";
    }
  }

  function format(str, params) {
    if (!params) return str;
    return String(str).replace(/\{(\w+)\}/g, (_, k) =>
      params[k] !== undefined ? String(params[k]) : `{${k}}`);
  }

  function t(key, fallback, params) {
    const lang = readLang();
    if (lang === "zh" && Object.prototype.hasOwnProperty.call(ZH, key)) {
      return format(ZH[key], params);
    }
    return format(fallback !== undefined ? fallback : key, params);
  }

  function cat(key, fallback) {
    const lang = readLang();
    if (lang === "zh" && CATEGORIES_ZH[key]) return CATEGORIES_ZH[key];
    return fallback || key;
  }

  function catSub(key, fallback) {
    const lang = readLang();
    if (lang === "zh" && CAT_SUBS_ZH[key]) return CAT_SUBS_ZH[key];
    return fallback || "";
  }

  function region(key, fallback) {
    const lang = readLang();
    if (lang === "zh" && REGIONS_ZH[key]) return REGIONS_ZH[key];
    return fallback || key;
  }

  function syncButtons(lang) {
    document.querySelectorAll("[data-lang-option]").forEach((btn) => {
      const active = btn.dataset.langOption === lang;
      btn.setAttribute("aria-pressed", String(active));
      btn.classList.toggle("is-active", active);
    });
  }

  function applyStaticDom(lang) {
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    document.documentElement.dataset.lang = lang;

    document.querySelectorAll("[data-zh]").forEach((el) => {
      if (el.dataset.i18n) return;
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      el.textContent = lang === "zh" && el.dataset.zh ? el.dataset.zh : el.dataset.enText;
    });

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      const key = el.dataset.i18n;
      if (lang === "zh" && ZH[key]) {
        if (key === "pains.need_more" && el.dataset.i18nCat) {
          el.textContent = format(ZH[key], { cat: cat(el.dataset.i18nCat, ""), rem: el.dataset.i18nRem || "1" });
        } else {
          el.textContent = ZH[key];
        }
      } else {
        el.textContent = el.dataset.enText;
      }
    });

    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      if (!el.dataset.enPh) el.dataset.enPh = el.getAttribute("placeholder") || "";
      const key = el.dataset.i18nPh;
      let val = lang === "zh" && ZH[key] ? ZH[key] : el.dataset.enPh;
      if (lang === "zh" && ZH[key] && el.dataset.i18nPhCat) {
        val = format(ZH[key], { cat: cat(el.dataset.i18nPhCat, "") });
      }
      el.setAttribute("placeholder", val);
    });

    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      if (!el.dataset.enTitle) el.dataset.enTitle = el.getAttribute("title") || "";
      const key = el.dataset.i18nTitle;
      el.setAttribute("title", lang === "zh" && ZH[key] ? ZH[key] : el.dataset.enTitle);
    });

    document.querySelectorAll("[data-i18n-cat], #category-filter option[value]:not([data-i18n]), select[name='category'] option[value]:not([data-i18n])").forEach((el) => {
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      const key = el.dataset.i18nCat || el.value;
      if (el.dataset.sub !== undefined) {
        if (!el.dataset.enSub) el.dataset.enSub = el.dataset.sub;
        el.dataset.sub = lang === "zh" && CAT_SUBS_ZH[key] ? CAT_SUBS_ZH[key] : el.dataset.enSub;
      }
      el.textContent = lang === "zh" && CATEGORIES_ZH[key] ? CATEGORIES_ZH[key] : el.dataset.enText;
    });

    document.querySelectorAll("[data-i18n-sub-cat]").forEach((el) => {
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      const key = el.dataset.i18nSubCat;
      el.textContent = lang === "zh" && CAT_SUBS_ZH[key] ? CAT_SUBS_ZH[key] : el.dataset.enText;
    });

    document.querySelectorAll("[data-i18n-pains-sub]").forEach((el) => {
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      const [cnt, lim] = (el.dataset.i18nPainsSub || "0/5").split("/");
      el.textContent = lang === "zh"
        ? format(ZH["pains.sub"], { count: cnt, limit: lim })
        : el.dataset.enText;
    });

    document.querySelectorAll("[data-i18n-sub]").forEach((el) => {
      if (!el.dataset.enSub) el.dataset.enSub = el.dataset.sub || "";
      const key = el.dataset.i18nSub;
      el.dataset.sub = lang === "zh" && ZH[key] ? ZH[key] : el.dataset.enSub;
    });

    document.querySelectorAll("[data-i18n-region]").forEach((el) => {
      if (!el.dataset.enText) el.dataset.enText = el.textContent;
      const key = el.dataset.i18nRegion;
      el.textContent = lang === "zh" && REGIONS_ZH[key] ? REGIONS_ZH[key] : el.dataset.enText;
    });

    syncButtons(lang);
  }

  function setLang(lang, persist = true) {
    const safe = VALID.has(lang) ? lang : "en";
    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEY, safe);
      } catch {}
    }
    if (document.readyState !== "loading") {
      applyStaticDom(safe);
    }
    listeners.forEach((fn) => {
      try { fn(safe); } catch {}
    });
  }

  document.documentElement.dataset.lang = readLang();

  document.addEventListener("DOMContentLoaded", () => {
    const lang = readLang();
    applyStaticDom(lang);
    listeners.forEach((fn) => {
      try { fn(lang); } catch {}
    });
  });

  document.addEventListener("click", (event) => {
    const btn = event.target.closest("[data-lang-option]");
    if (!btn) return;
    setLang(btn.dataset.langOption, true);
  });

  window.AuraI18n = {
    t,
    cat,
    catSub,
    region,
    getLang: readLang,
    setLang,
    applyStatic: () => applyStaticDom(readLang()),
    onChange: (fn) => { listeners.add(fn); return () => listeners.delete(fn); },
  };
})();
