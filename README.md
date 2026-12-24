# 国际与补充节日日历 · Extra Holidays ICS

补充 Apple 系统自带「中国大陆节假日」未覆盖的常见西方节日、亲情与国际纪念日、中国传统民俗节日及现代生活节点，覆盖 **2024 – 2035 年**（共 53 个节日 / 636 条日程），严格遵循 RFC 5545 标准。

- **GitHub Pages 预览与订阅页**：<https://blandalpha.github.io/holidays-calendar/>
- **完整日历订阅（推荐）**：
  - HTTPS：`https://blandalpha.github.io/holidays-calendar/holidays.ics`
  - Apple 一键订阅：`webcal://blandalpha.github.io/holidays-calendar/holidays.ics`

## 分主题订阅源

如果只需要部分分类，可以单独订阅以下日历源（与系统「中国大陆节假日」零重复）：

| 分类 | 包含节日示例 | 数量/年 | 订阅链接 |
| :--- | :--- | :---: | :--- |
| **西方与欧美节日** | 情人节、白色情人节、愚人节、受难日、复活节、万圣节前夜、万圣节、感恩节、黑五、网一、平安夜、圣诞节、节礼日、跨年夜 | 15 | `https://blandalpha.github.io/holidays-calendar/feeds/western.ics` |
| **亲情与国际纪念日** | 国际妇女节、植树节、3·15、世界睡眠日、地球日、读书日、五四青年节、护士节、母亲节、儿童节、环境日、父亲节、建军节、教师节、心理健康日、粮食日、男人节、艾滋病日 | 18 | `https://blandalpha.github.io/holidays-calendar/feeds/international.ics` |
| **中国传统民俗（苹果未覆盖）** | 腊八节、北方小年、南方小年、破五迎财神、元宵节、龙抬头、上巳节（三月三）、七夕节、中元节、重阳节、寒衣节、下元节、冬至 | 13 | `https://blandalpha.github.io/holidays-calendar/feeds/chinese-folk.ics` |
| **现代生活与科技趣味** | 圆周率日（π 节）、星球大战日、520 网络情人节、618、1024 程序员节、双十一、双十二 | 7 | `https://blandalpha.github.io/holidays-calendar/feeds/modern-life.ics` |

## 订阅方式

- **iPhone / iPad**：打开 [GitHub Pages 页面](https://blandalpha.github.io/holidays-calendar/) 点击「一键订阅（Apple 日历）」，或在「日历」App →「添加日历」→「添加订阅日历」中粘贴上方 HTTPS 链接。
- **Mac**：在「日历」中按 `⌥ + ⌘ + S` 新建日历订阅，粘贴链接并选择自动刷新周期为「每周」。
- **Google Calendar**：网页端左侧「其他日历」→ `+` →「通过网址」粘贴 HTTPS 链接。
- **Outlook**：添加日历 →「从网络订阅」粘贴 HTTPS 链接。

## 本地重新生成

```bash
pip install lunardate cnlunar
python3 scripts/generate_ics.py
```

脚本会通过 `lunardate` 与 `cnlunar` 双重校验所有农历节日与冬至节气，并按格里高利历算法精确计算复活节、受难日、母亲节、父亲节及感恩节等浮动日期。
