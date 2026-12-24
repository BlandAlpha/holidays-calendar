#!/usr/bin/env python3
"""
Generate RFC 5545 compliant .ics holiday calendars (2024-2035) and structured JSON data
for Western, International, Apple-CN-uncovered Chinese folk festivals, and Modern life days.
"""

from __future__ import annotations

import datetime
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List

import cnlunar
from lunardate import LunarDate

START_YEAR = 2024
END_YEAR = 2035
REPO_DOMAIN = "holidays-calendar.blandalpha.github.io"
ROOT_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class HolidayDef:
    slug: str
    name: str
    en_name: str
    category: str  # western | international | chinese-folk | modern-life
    rule_label: str
    description: str
    emoji: str
    dates_fn: Callable[[int, int], List[datetime.date]]


# ---------------------------------------------------------------------------
# Date calculation helpers
# ---------------------------------------------------------------------------

def fixed_solar(month: int, day: int) -> Callable[[int, int], List[datetime.date]]:
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        return [datetime.date(y, month, day) for y in range(start_year, end_year + 1)]
    return _calc


def nth_weekday(month: int, weekday: int, n: int) -> Callable[[int, int], List[datetime.date]]:
    """weekday: Monday=0 .. Sunday=6, n: 1-based occurrence."""
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        result = []
        for y in range(start_year, end_year + 1):
            first = datetime.date(y, month, 1)
            offset = (weekday - first.weekday()) % 7
            day = 1 + offset + (n - 1) * 7
            result.append(datetime.date(y, month, day))
        return result
    return _calc


def easter_sunday(year: int) -> datetime.date:
    """Anonymous Gregorian algorithm (Meeus/Jones/Butcher)."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(year, month, day)


def easter_offset(days: int) -> Callable[[int, int], List[datetime.date]]:
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        return [easter_sunday(y) + datetime.timedelta(days=days) for y in range(start_year, end_year + 1)]
    return _calc


def thanksgiving_offset(days: int) -> Callable[[int, int], List[datetime.date]]:
    thursday_fn = nth_weekday(11, 3, 4)  # 4th Thursday of November (Thu=3)
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        return [d + datetime.timedelta(days=days) for d in thursday_fn(start_year, end_year)]
    return _calc


def lunar_festival(lunar_month: int, lunar_day: int) -> Callable[[int, int], List[datetime.date]]:
    """
    Convert a Chinese lunar date (non-leap month) to all Gregorian dates falling within [start_year, end_year].
    Handles year-boundary festivals like Laba (12/8) and Xiaonian (12/23, 12/24) cleanly.
    Cross-verifies each date against cnlunar.
    """
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        results: List[datetime.date] = []
        for ly in range(start_year - 1, end_year + 2):
            solar = LunarDate(ly, lunar_month, lunar_day, 0).to_solar_date()
            if start_year <= solar.year <= end_year:
                # Cross-check with cnlunar
                check = cnlunar.Lunar(datetime.datetime(solar.year, solar.month, solar.day, 12, 0), godType="8char")
                assert (check.lunarMonth, check.lunarDay, check.isLunarLeapMonth) == (
                    lunar_month,
                    lunar_day,
                    False,
                ), f"Lunar mismatch for {solar}: expected ({lunar_month}, {lunar_day}), got ({check.lunarMonth}, {check.lunarDay}, leap={check.isLunarLeapMonth})"
                results.append(solar)
        return sorted(set(results))
    return _calc


def solar_term_date(term_name: str, approx_month: int, day_range: range) -> Callable[[int, int], List[datetime.date]]:
    def _calc(start_year: int, end_year: int) -> List[datetime.date]:
        results: List[datetime.date] = []
        for y in range(start_year, end_year + 1):
            found = None
            for day in day_range:
                lunar_obj = cnlunar.Lunar(datetime.datetime(y, approx_month, day, 12, 0), godType="8char")
                if lunar_obj.todaySolarTerms == term_name:
                    found = datetime.date(y, approx_month, day)
                    break
            if found is None:
                raise RuntimeError(f"Could not locate solar term {term_name} in {y}")
            results.append(found)
        return results
    return _calc


# ---------------------------------------------------------------------------
# Curated holiday definitions (zero overlap with Apple CN 7 statutory holidays)
# ---------------------------------------------------------------------------

CATEGORIES = {
    "western": {
        "id": "western",
        "name": "西方与欧美节日",
        "short": "西方节日",
        "description": "情人节、白色情人节、愚人节、复活节、万圣夜、感恩节、黑五、平安夜、圣诞节与跨年夜等",
        "color": "#C85A32",
        "feed_path": "feeds/western.ics",
    },
    "international": {
        "id": "international",
        "name": "亲情与国际纪念日",
        "short": "亲情与国际",
        "description": "母亲节、父亲节、妇女节、儿童节、青年节、教师节、地球日与读书日等重要日期",
        "color": "#2E7D6B",
        "feed_path": "feeds/international.ics",
    },
    "chinese-folk": {
        "id": "chinese-folk",
        "name": "中国传统民俗（苹果未覆盖）",
        "short": "传统民俗",
        "description": "腊八、南北小年、破五迎财神、元宵、龙抬头、上巳、七夕、中元、重阳、寒衣与冬至",
        "color": "#B33A3A",
        "feed_path": "feeds/chinese-folk.ics",
    },
    "modern-life": {
        "id": "modern-life",
        "name": "现代生活与科技趣味",
        "short": "生活与趣味",
        "description": "520、618、1024 程序员节、双十一、双十二、圆周率日与星球大战日",
        "color": "#3C649F",
        "feed_path": "feeds/modern-life.ics",
    },
}

HOLIDAYS: List[HolidayDef] = [
    # --- Western & Cultural ---
    HolidayDef(
        slug="valentines-day",
        name="情人节",
        en_name="Valentine's Day",
        category="western",
        rule_label="公历 2月14日",
        description="西方传统浪漫节日，表达爱意、互赠鲜花与巧克力。",
        emoji="🌹",
        dates_fn=fixed_solar(2, 14),
    ),
    HolidayDef(
        slug="white-day",
        name="白色情人节",
        en_name="White Day",
        category="western",
        rule_label="公历 3月14日",
        description="流行于东亚的回礼日，通常在情人节一个月后回应心意。",
        emoji="🤍",
        dates_fn=fixed_solar(3, 14),
    ),
    HolidayDef(
        slug="st-patricks-day",
        name="圣帕特里克节",
        en_name="St. Patrick's Day",
        category="western",
        rule_label="公历 3月17日",
        description="爱尔兰传统节日，以绿色服饰、三叶草与游行庆祝闻名。",
        emoji="☘️",
        dates_fn=fixed_solar(3, 17),
    ),
    HolidayDef(
        slug="april-fools-day",
        name="愚人节",
        en_name="April Fools' Day",
        category="western",
        rule_label="公历 4月1日",
        description="以善意玩笑、脑洞企划与彩蛋整活为传统的趣味节日。",
        emoji="🃏",
        dates_fn=fixed_solar(4, 1),
    ),
    HolidayDef(
        slug="good-friday",
        name="耶稣受难日",
        en_name="Good Friday",
        category="western",
        rule_label="复活节前的星期五",
        description="欧美及香港等多地法定公众假期，欧美金融市场通常休市。",
        emoji="🕯️",
        dates_fn=easter_offset(-2),
    ),
    HolidayDef(
        slug="easter-sunday",
        name="复活节",
        en_name="Easter Sunday",
        category="western",
        rule_label="春分月圆后第一个星期日",
        description="西方重要传统节日，象征重生与希望，习俗包括彩蛋与复活节兔。",
        emoji="🐣",
        dates_fn=easter_offset(0),
    ),
    HolidayDef(
        slug="halloween",
        name="万圣节前夜",
        en_name="Halloween",
        category="western",
        rule_label="公历 10月31日",
        description="大家最常庆祝的万圣夜，习俗有南瓜灯、变装派对与 Trick-or-Treat。",
        emoji="🎃",
        dates_fn=fixed_solar(10, 31),
    ),
    HolidayDef(
        slug="all-saints-day",
        name="万圣节（诸圣节）",
        en_name="All Saints' Day",
        category="western",
        rule_label="公历 11月1日",
        description="西方基督教传统诸圣节，紧随 10 月 31 日万圣夜之后。",
        emoji="✨",
        dates_fn=fixed_solar(11, 1),
    ),
    HolidayDef(
        slug="thanksgiving",
        name="感恩节",
        en_name="Thanksgiving Day",
        category="western",
        rule_label="11月第四个星期四",
        description="北美传统团聚节日，吃火鸡、南瓜派并向亲友表达感谢。",
        emoji="🦃",
        dates_fn=thanksgiving_offset(0),
    ),
    HolidayDef(
        slug="black-friday",
        name="黑色星期五",
        en_name="Black Friday",
        category="western",
        rule_label="感恩节次日（11月第四个星期五）",
        description="欧美年度最大折扣季开端，海淘、数码与游戏秋促常在此时开启。",
        emoji="🛍️",
        dates_fn=thanksgiving_offset(1),
    ),
    HolidayDef(
        slug="cyber-monday",
        name="网络星期一",
        en_name="Cyber Monday",
        category="western",
        rule_label="感恩节后的星期一",
        description="黑五后的线上电商与软件订阅折扣日。",
        emoji="💻",
        dates_fn=thanksgiving_offset(4),
    ),
    HolidayDef(
        slug="christmas-eve",
        name="平安夜",
        en_name="Christmas Eve",
        category="western",
        rule_label="公历 12月24日",
        description="圣诞节前夕，送平安果、布置圣诞树、与家人朋友共进晚餐。",
        emoji="🍎",
        dates_fn=fixed_solar(12, 24),
    ),
    HolidayDef(
        slug="christmas-day",
        name="圣诞节",
        en_name="Christmas Day",
        category="western",
        rule_label="公历 12月25日",
        description="西方最盛大的传统节日，互赠礼物与欢聚庆典。",
        emoji="🎄",
        dates_fn=fixed_solar(12, 25),
    ),
    HolidayDef(
        slug="boxing-day",
        name="节礼日",
        en_name="Boxing Day",
        category="western",
        rule_label="公历 12月26日",
        description="英联邦多国及香港公众假期，也是传统年末购物折扣日。",
        emoji="🎁",
        dates_fn=fixed_solar(12, 26),
    ),
    HolidayDef(
        slug="new-years-eve",
        name="跨年夜",
        en_name="New Year's Eve",
        category="western",
        rule_label="公历 12月31日",
        description="公历一年的最后一天，跨年倒数与迎接新年。",
        emoji="🎆",
        dates_fn=fixed_solar(12, 31),
    ),

    # --- Family & International Days ---
    HolidayDef(
        slug="womens-day",
        name="国际妇女节",
        en_name="International Women's Day",
        category="international",
        rule_label="公历 3月8日",
        description="三八国际劳动妇女节，中国部分单位女性放假半天。",
        emoji="💐",
        dates_fn=fixed_solar(3, 8),
    ),
    HolidayDef(
        slug="arbor-day",
        name="植树节",
        en_name="Arbor Day",
        category="international",
        rule_label="公历 3月12日",
        description="倡导植树造林、保护绿水青山的纪念日。",
        emoji="🌱",
        dates_fn=fixed_solar(3, 12),
    ),
    HolidayDef(
        slug="consumer-rights-day",
        name="国际消费者权益日",
        en_name="World Consumer Rights Day",
        category="international",
        rule_label="公历 3月15日",
        description="3·15 消费者权益保护日，关注消费安全与权益维护。",
        emoji="🛡️",
        dates_fn=fixed_solar(3, 15),
    ),
    HolidayDef(
        slug="world-sleep-day",
        name="世界睡眠日",
        en_name="World Sleep Day",
        category="international",
        rule_label="公历 3月21日",
        description="提醒关注规律作息与高质量睡眠（中国睡眠研究会定于 3 月 21 日）。",
        emoji="🌙",
        dates_fn=fixed_solar(3, 21),
    ),
    HolidayDef(
        slug="earth-day",
        name="世界地球日",
        en_name="Earth Day",
        category="international",
        rule_label="公历 4月22日",
        description="全球性环境保护纪念日，倡导可持续生活方式。",
        emoji="🌍",
        dates_fn=fixed_solar(4, 22),
    ),
    HolidayDef(
        slug="world-book-day",
        name="世界读书日",
        en_name="World Book Day",
        category="international",
        rule_label="公历 4月23日",
        description="联合国教科文组织设立的世界图书与版权日，适合挑一本好书阅读。",
        emoji="📚",
        dates_fn=fixed_solar(4, 23),
    ),
    HolidayDef(
        slug="youth-day",
        name="五四青年节",
        en_name="Youth Day",
        category="international",
        rule_label="公历 5月4日",
        description="纪念五四运动，14 至 28 周岁青年按规定放假半天。",
        emoji="🔥",
        dates_fn=fixed_solar(5, 4),
    ),
    HolidayDef(
        slug="nurses-day",
        name="国际护士节",
        en_name="International Nurses Day",
        category="international",
        rule_label="公历 5月12日",
        description="纪念南丁格尔诞辰，致敬全球护理与医护工作者。",
        emoji="🩺",
        dates_fn=fixed_solar(5, 12),
    ),
    HolidayDef(
        slug="mothers-day",
        name="母亲节",
        en_name="Mother's Day",
        category="international",
        rule_label="5月第二个星期日",
        description="感恩母亲的节日，记得给妈妈打个电话、送束康乃馨或准备一份礼物。",
        emoji="🌺",
        dates_fn=nth_weekday(5, 6, 2),  # Sunday=6
    ),
    HolidayDef(
        slug="childrens-day",
        name="国际儿童节",
        en_name="Children's Day",
        category="international",
        rule_label="公历 6月1日",
        description="六一国际儿童节，祝小朋友和保持童心的大朋友节日快乐。",
        emoji="🎈",
        dates_fn=fixed_solar(6, 1),
    ),
    HolidayDef(
        slug="world-environment-day",
        name="世界环境日",
        en_name="World Environment Day",
        category="international",
        rule_label="公历 6月5日",
        description="联合国环境规划署倡导的全球环保纪念日。",
        emoji="🌿",
        dates_fn=fixed_solar(6, 5),
    ),
    HolidayDef(
        slug="fathers-day",
        name="父亲节",
        en_name="Father's Day",
        category="international",
        rule_label="6月第三个星期日",
        description="感恩父亲的节日，记得向爸爸表达关心与感谢。",
        emoji="👔",
        dates_fn=nth_weekday(6, 6, 3),  # Sunday=6
    ),
    HolidayDef(
        slug="army-day",
        name="建军节",
        en_name="PLA Day",
        category="international",
        rule_label="公历 8月1日",
        description="中国人民解放军建军纪念日（八一建军节）。",
        emoji="⭐",
        dates_fn=fixed_solar(8, 1),
    ),
    HolidayDef(
        slug="teachers-day",
        name="教师节",
        en_name="Teachers' Day",
        category="international",
        rule_label="公历 9月10日",
        description="中国教师节，向恩师与教育工作者送上祝福。",
        emoji="🎓",
        dates_fn=fixed_solar(9, 10),
    ),
    HolidayDef(
        slug="world-mental-health-day",
        name="世界心理健康日",
        en_name="World Mental Health Day",
        category="international",
        rule_label="公历 10月10日",
        description="关注情绪管理与心理健康，给自己留一点松弛感。",
        emoji="🫧",
        dates_fn=fixed_solar(10, 10),
    ),
    HolidayDef(
        slug="world-food-day",
        name="世界粮食日",
        en_name="World Food Day",
        category="international",
        rule_label="公历 10月16日",
        description="联合国粮农组织设立，倡导珍惜粮食、减少食物浪费。",
        emoji="🌾",
        dates_fn=fixed_solar(10, 16),
    ),
    HolidayDef(
        slug="mens-day",
        name="国际男人节",
        en_name="International Men's Day",
        category="international",
        rule_label="公历 11月19日",
        description="关注男性身心健康与家庭、社会角色贡献的国际纪念日。",
        emoji="🧭",
        dates_fn=fixed_solar(11, 19),
    ),
    HolidayDef(
        slug="world-aids-day",
        name="世界艾滋病日",
        en_name="World AIDS Day",
        category="international",
        rule_label="公历 12月1日",
        description="红丝带公益纪念日，倡导科学防治与消除歧视。",
        emoji="🎗️",
        dates_fn=fixed_solar(12, 1),
    ),

    # --- Chinese Folk & Traditional (Uncovered by Apple CN) ---
    HolidayDef(
        slug="laba-festival",
        name="腊八节",
        en_name="Laba Festival",
        category="chinese-folk",
        rule_label="农历腊月初八",
        description="“小孩小孩你别馋，过了腊八就是年。”喝腊八粥、泡腊八蒜，拉开了过年序幕。",
        emoji="🥣",
        dates_fn=lunar_festival(12, 8),
    ),
    HolidayDef(
        slug="northern-xiaonian",
        name="北方小年",
        en_name="Northern Little New Year",
        category="chinese-folk",
        rule_label="农历腊月廿三",
        description="北方传统祭灶日，吃灶糖、大扫除，准备迎接春节。",
        emoji="🧹",
        dates_fn=lunar_festival(12, 23),
    ),
    HolidayDef(
        slug="southern-xiaonian",
        name="南方小年",
        en_name="Southern Little New Year",
        category="chinese-folk",
        rule_label="农历腊月廿四",
        description="南方传统祭灶掸尘日，辞旧迎新备年货。",
        emoji="🏮",
        dates_fn=lunar_festival(12, 24),
    ),
    HolidayDef(
        slug="powu-god-of-wealth",
        name="破五 · 迎财神",
        en_name="Day of the God of Wealth",
        category="chinese-folk",
        rule_label="农历正月初五",
        description="民俗“破五节”，迎财神、吃饺子，商铺多于此日开市。",
        emoji="🧧",
        dates_fn=lunar_festival(1, 5),
    ),
    HolidayDef(
        slug="lantern-festival",
        name="元宵节",
        en_name="Lantern Festival",
        category="chinese-folk",
        rule_label="农历正月十五",
        description="上元佳节，吃汤圆/元宵、赏花灯、猜灯谜，标志着春节圆满收官。",
        emoji="🍡",
        dates_fn=lunar_festival(1, 15),
    ),
    HolidayDef(
        slug="longtaitou",
        name="龙抬头",
        en_name="Dragon Head-Raising Day",
        category="chinese-folk",
        rule_label="农历二月初二",
        description="春龙节，“二月二，龙抬头”，民间素有剃龙头、吃春饼的习俗。",
        emoji="🐉",
        dates_fn=lunar_festival(2, 2),
    ),
    HolidayDef(
        slug="shangsi-festival",
        name="上巳节（三月三）",
        en_name="Shangsi Festival",
        category="chinese-folk",
        rule_label="农历三月初三",
        description="古老的春日踏青与祓禊佳节，亦是壮族等民族盛大的“三月三”歌圩节。",
        emoji="🌸",
        dates_fn=lunar_festival(3, 3),
    ),
    HolidayDef(
        slug="qixi-festival",
        name="七夕节",
        en_name="Qixi Festival",
        category="chinese-folk",
        rule_label="农历七月初七",
        description="中国传统情人节与乞巧节，牛郎织女鹊桥相会之夜。",
        emoji="🌌",
        dates_fn=lunar_festival(7, 7),
    ),
    HolidayDef(
        slug="zhongyuan-festival",
        name="中元节",
        en_name="Zhongyuan Festival",
        category="chinese-folk",
        rule_label="农历七月十五",
        description="传统祭祖与放河灯的民俗节日，追思先人。",
        emoji="🪷",
        dates_fn=lunar_festival(7, 15),
    ),
    HolidayDef(
        slug="chongyang-festival",
        name="重阳节",
        en_name="Double Ninth Festival",
        category="chinese-folk",
        rule_label="农历九月初九",
        description="登高望远、赏菊插茱萸，也是法定“老年节”（敬老节）。",
        emoji="🌼",
        dates_fn=lunar_festival(9, 9),
    ),
    HolidayDef(
        slug="hanyi-festival",
        name="寒衣节",
        en_name="Winter Clothing Day",
        category="chinese-folk",
        rule_label="农历十月初一",
        description="中国传统祭祀节日，天气转寒，寄托对逝去亲人的思念。",
        emoji="🍂",
        dates_fn=lunar_festival(10, 1),
    ),
    HolidayDef(
        slug="xiayuan-festival",
        name="下元节",
        en_name="Xiayuan Festival",
        category="chinese-folk",
        rule_label="农历十月十五",
        description="三元节之一（上元天官、中元地官、下元水官），传统祈福消灾日。",
        emoji="🌊",
        dates_fn=lunar_festival(10, 15),
    ),
    HolidayDef(
        slug="winter-solstice",
        name="冬至",
        en_name="Winter Solstice",
        category="chinese-folk",
        rule_label="二十四节气（约12月21-22日）",
        description="“冬至大如年”，北吃饺子、南吃汤圆，北半球白昼最短之日，自此数九寒天。",
        emoji="🥟",
        dates_fn=solar_term_date("冬至", 12, range(20, 24)),
    ),

    # --- Modern Life, Tech & Shopping ---
    HolidayDef(
        slug="pi-day",
        name="圆周率日（π 节）",
        en_name="Pi Day",
        category="modern-life",
        rule_label="公历 3月14日",
        description="纪念数学常数 π ≈ 3.14159，顺便也是爱因斯坦诞辰，适合吃块派（Pie）。",
        emoji="🥧",
        dates_fn=fixed_solar(3, 14),
    ),
    HolidayDef(
        slug="star-wars-day",
        name="星球大战日",
        en_name="Star Wars Day",
        category="modern-life",
        rule_label="公历 5月4日",
        description="May the 4th be with you! 全球星战迷与极客文化纪念日。",
        emoji="⚔️",
        dates_fn=fixed_solar(5, 4),
    ),
    HolidayDef(
        slug="520-day",
        name="520 网络情人节",
        en_name="520 Day",
        category="modern-life",
        rule_label="公历 5月20日",
        description="因谐音“我爱你”流行起来的现代告白与表白日。",
        emoji="💌",
        dates_fn=fixed_solar(5, 20),
    ),
    HolidayDef(
        slug="618-shopping",
        name="618 年中大促",
        en_name="618 Shopping Festival",
        category="modern-life",
        rule_label="公历 6月18日",
        description="国内主流电商年中大促正日，换机与囤货重要时间节点。",
        emoji="📦",
        dates_fn=fixed_solar(6, 18),
    ),
    HolidayDef(
        slug="programmers-day-1024",
        name="1024 程序员节",
        en_name="1024 Programmers' Day",
        category="modern-life",
        rule_label="公历 10月24日",
        description="2¹⁰ = 1024，中国科技与开发者社区的专属节日，愿代码永无 Bug。",
        emoji="⌨️",
        dates_fn=fixed_solar(10, 24),
    ),
    HolidayDef(
        slug="double-eleven",
        name="双十一（光棍节 / 购物节）",
        en_name="Singles' Day / Double 11",
        category="modern-life",
        rule_label="公历 11月11日",
        description="由校园“光棍节”演变而来的全球最大年度电商狂欢节。",
        emoji="🛒",
        dates_fn=fixed_solar(11, 11),
    ),
    HolidayDef(
        slug="double-twelve",
        name="双十二",
        en_name="Double 12",
        category="modern-life",
        rule_label="公历 12月12日",
        description="年末电商返场与线下消费促销节点。",
        emoji="🏷️",
        dates_fn=fixed_solar(12, 12),
    ),
]


# ---------------------------------------------------------------------------
# RFC 5545 formatting helpers
# ---------------------------------------------------------------------------

def ics_escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def fold_ics_line(line: str, limit: int = 75) -> str:
    """Fold a single content line so no segment exceeds 75 UTF-8 octets."""
    raw = line.encode("utf-8")
    if len(raw) <= limit:
        return line

    chunks: List[str] = []
    current = ""
    current_bytes = 0
    first_line = True

    for ch in line:
        ch_bytes = len(ch.encode("utf-8"))
        max_len = limit if first_line else limit - 1  # account for leading space
        if current_bytes + ch_bytes > max_len:
            chunks.append(current)
            current = ch
            current_bytes = ch_bytes
            first_line = False
        else:
            current += ch
            current_bytes += ch_bytes

    if current:
        chunks.append(current)

    return "\r\n ".join(chunks)


def build_ics(
    cal_name: str,
    cal_desc: str,
    color_hex: str,
    events: List[dict],
    dtstamp: str,
) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//BlandAlpha//Extra Holidays Calendar//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"NAME:{ics_escape(cal_name)}",
        f"X-WR-CALNAME:{ics_escape(cal_name)}",
        f"DESCRIPTION:{ics_escape(cal_desc)}",
        f"X-WR-CALDESC:{ics_escape(cal_desc)}",
        "X-WR-TIMEZONE:Asia/Shanghai",
        f"X-APPLE-CALENDAR-COLOR:{color_hex}",
        "REFRESH-INTERVAL;VALUE=DURATION:P1W",
        "X-PUBLISHED-TTL:P1W",
    ]

    for ev in events:
        start_date = datetime.date.fromisoformat(ev["date"])
        end_date = start_date + datetime.timedelta(days=1)
        uid = f"{ev['slug']}-{ev['date']}@{REPO_DOMAIN}"
        desc = (
            f"{ev['en_name']}｜{ev['rule_label']}\n"
            f"{ev['description']}\n"
            f"分类：{CATEGORIES[ev['category']]['name']}"
        )
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{dtstamp}",
                f"DTSTART;VALUE=DATE:{start_date.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{end_date.strftime('%Y%m%d')}",
                f"SUMMARY:{ics_escape(ev['name'])}",
                f"DESCRIPTION:{ics_escape(desc)}",
                f"CATEGORIES:{ics_escape(CATEGORIES[ev['category']]['short'])}",
                "STATUS:CONFIRMED",
                "TRANSP:TRANSPARENT",
                "SEQUENCE:0",
                "END:VEVENT",
            ]
        )

    lines.append("END:VCALENDAR")
    folded = [fold_ics_line(line) for line in lines]
    return "\r\n".join(folded) + "\r\n"


def main() -> None:
    dtstamp = "20261224T000000Z"
    all_events: List[dict] = []
    definitions_json: List[dict] = []

    for h in HOLIDAYS:
        dates = h.dates_fn(START_YEAR, END_YEAR)
        definitions_json.append(
            {
                "slug": h.slug,
                "name": h.name,
                "en_name": h.en_name,
                "category": h.category,
                "rule_label": h.rule_label,
                "description": h.description,
                "emoji": h.emoji,
            }
        )
        for d in dates:
            all_events.append(
                {
                    "slug": h.slug,
                    "name": h.name,
                    "en_name": h.en_name,
                    "category": h.category,
                    "rule_label": h.rule_label,
                    "description": h.description,
                    "emoji": h.emoji,
                    "date": d.isoformat(),
                    "year": d.year,
                    "month": d.month,
                    "day": d.day,
                }
            )

    all_events.sort(key=lambda e: (e["date"], e["category"], e["slug"]))

    # Write master calendar
    master_ics = build_ics(
        cal_name="国际与补充节日日历",
        cal_desc="补充 Apple 中国大陆节假日未覆盖的西方节日、亲情国际纪念日、中国传统民俗与现代生活节日（2024-2035）。",
        color_hex="#D95D39",
        events=all_events,
        dtstamp=dtstamp,
    )
    (ROOT_DIR / "holidays.ics").write_bytes(master_ics.encode("utf-8"))

    # Write category feeds
    feeds_dir = ROOT_DIR / "feeds"
    feeds_dir.mkdir(parents=True, exist_ok=True)
    for cat_id, meta in CATEGORIES.items():
        cat_events = [e for e in all_events if e["category"] == cat_id]
        cat_ics = build_ics(
            cal_name=f"补充节日 · {meta['short']}",
            cal_desc=meta["description"],
            color_hex=meta["color"],
            events=cat_events,
            dtstamp=dtstamp,
        )
        (ROOT_DIR / meta["feed_path"]).write_bytes(cat_ics.encode("utf-8"))

    # Write JSON data for GitHub Pages UI
    data_dir = ROOT_DIR / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "meta": {
            "start_year": START_YEAR,
            "end_year": END_YEAR,
            "generated_at": dtstamp,
            "holiday_count": len(HOLIDAYS),
            "event_count": len(all_events),
            "master_feed": "holidays.ics",
        },
        "categories": list(CATEGORIES.values()),
        "definitions": definitions_json,
        "events": all_events,
    }
    (data_dir / "holidays.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Generated {len(HOLIDAYS)} holiday types, {len(all_events)} total VEVENT entries ({START_YEAR}-{END_YEAR}).")
    for cat_id, meta in CATEGORIES.items():
        cnt = sum(1 for h in HOLIDAYS if h.category == cat_id)
        ev_cnt = sum(1 for e in all_events if e["category"] == cat_id)
        print(f"  - {meta['name']}: {cnt} holidays ({ev_cnt} events) -> {meta['feed_path']}")


if __name__ == "__main__":
    main()
