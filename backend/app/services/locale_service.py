import copy
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.redis_client import redis_client
from app.services.readable_formatter import format_field_label, split_camel_case

logger = logging.getLogger(__name__)

DDRAGON_CDN = "https://ddragon.leagueoflegends.com/cdn"
LOCALE_CACHE_TTL_SEC = 86400  # 24 hours

# Official 25 leagueoflegends.com / Riot Data Dragon locales -> (lang_bundle, LLM language name)
SUPPORTED_LOCALES: Dict[str, Tuple[str, str]] = {
    "tr_TR": ("tr", "Turkish"),
    "en_US": ("en", "English"),
    "en_GB": ("en", "English"),
    "en_AU": ("en", "English"),
    "en_PH": ("en", "English"),
    "en_SG": ("en", "English"),
    "de_DE": ("de", "German"),
    "es_ES": ("es", "Spanish"),
    "es_MX": ("es", "Spanish (Latin America)"),
    "fr_FR": ("fr", "French"),
    "it_IT": ("it", "Italian"),
    "pt_BR": ("pt", "Portuguese (Brazil)"),
    "pl_PL": ("pl", "Polish"),
    "ru_RU": ("ru", "Russian"),
    "cs_CZ": ("cs", "Czech"),
    "el_GR": ("el", "Greek"),
    "hu_HU": ("hu", "Hungarian"),
    "ro_RO": ("ro", "Romanian"),
    "ar_AE": ("ar", "Arabic"),
    "ja_JP": ("ja", "Japanese"),
    "ko_KR": ("ko", "Korean"),
    "zh_TW": ("zh-TW", "Traditional Chinese"),
    "th_TH": ("th", "Thai"),
    "vi_VN": ("vi", "Vietnamese"),
    "id_ID": ("id", "Indonesian"),
}

_MEMORY_CACHE: Dict[str, Dict[str, Any]] = {}

STAT_LABELS_EN: Dict[str, str] = {
    "base_hp": "Base Health",
    "hp_growth": "Health Growth",
    "base_mp": "Base Mana",
    "mp_growth": "Mana Growth",
    "base_ad": "Base Attack Damage (AD)",
    "ad_growth": "AD Growth",
    "base_armor": "Base Armor",
    "armor_growth": "Armor Growth",
    "base_mr": "Base Magic Resist (MR)",
    "mr_growth": "MR Growth",
    "base_attack_speed": "Base Attack Speed",
    "attack_speed_growth": "Attack Speed Growth",
    "attack_range": "Attack Range",
    "move_speed": "Move Speed",
    "base_hp_regen": "Base Health Regen",
    "hp_regen_growth": "Health Regen Growth",
    "base_mp_regen": "Base Mana Regen",
    "mp_regen_growth": "Mana Regen Growth",
}

TARGET_LABELS_I18N: Dict[str, Dict[str, str]] = {
    "tr": {"squishy": "Kırılgan (ADC/Büyücü)", "bruiser": "Dövüşçü (Bruiser)", "tank": "Tank"},
    "en": {"squishy": "Squishy (ADC/Mage)", "bruiser": "Bruiser", "tank": "Tank"},
    "de": {"squishy": "Fragil (ADC/Magier)", "bruiser": "Kämpfer", "tank": "Tank"},
    "es": {"squishy": "Frágil (ADC/Mago)", "bruiser": "Luchador", "tank": "Tanque"},
    "fr": {"squishy": "Fragile (ADC/Mage)", "bruiser": "Combattant", "tank": "Tank"},
    "it": {"squishy": "Fragile (ADC/Mago)", "bruiser": "Combattente", "tank": "Tank"},
    "pt": {"squishy": "Frágil (ADC/Mago)", "bruiser": "Lutador", "tank": "Tanque"},
    "pl": {"squishy": "Kruchy (ADC/Mag)", "bruiser": "Wojownik", "tank": "Tank"},
    "ru": {"squishy": "Хрупкий (ADC/Маг)", "bruiser": "Боец", "tank": "Танк"},
    "cs": {"squishy": "Křehký (ADC/Mág)", "bruiser": "Bojovník", "tank": "Tank"},
    "el": {"squishy": "Εύθραυστος", "bruiser": "Μαχητής", "tank": "Tank"},
    "hu": {"squishy": "Törékeny", "bruiser": "Harcos", "tank": "Tank"},
    "ro": {"squishy": "Fragil", "bruiser": "Luptător", "tank": "Tanc"},
    "ar": {"squishy": "هش", "bruiser": "مقاتل", "tank": "تانك"},
    "ja": {"squishy": "柔らかい敵", "bruiser": "ファイター", "tank": "タンク"},
    "ko": {"squishy": "물몸 (딜러)", "bruiser": "브루저", "tank": "탱커"},
    "zh-TW": {"squishy": "脆皮", "bruiser": "鬥士", "tank": "坦克"},
    "th": {"squishy": "ตัวบาง", "bruiser": "ไฟต์เตอร์", "tank": "แทงก์"},
    "vi": {"squishy": "Máu giấy", "bruiser": "Đấu sĩ", "tank": "Đỡ đòn"},
    "id": {"squishy": "Tipis (Squishy)", "bruiser": "Fighter", "tank": "Tank"},
}

ROLE_LABELS_I18N: Dict[str, Dict[str, str]] = {
    "tr": {
        "top": "Üst Koridor (Top)",
        "jungle": "Orman (Jungle)",
        "mid": "Orta Koridor (Mid)",
        "adc": "Alt Koridor (ADC / Bot)",
        "support": "Destek (Support)",
        "aram": "Tek Koridor (ARAM)",
        "aram_mayhem": "Tek Koridor (ARAM: Mayhem)",
    },
    "en": {
        "top": "Top Lane",
        "jungle": "Jungle",
        "mid": "Mid Lane",
        "adc": "Bot Lane (ADC)",
        "support": "Support",
        "aram": "Single Lane (ARAM)",
        "aram_mayhem": "Single Lane (ARAM: Mayhem)",
    },
    "de": {"top": "Top-Lane", "jungle": "Jungle", "mid": "Mid-Lane", "adc": "Bot-Lane (ADC)", "support": "Support", "aram": "Einzel-Lane (ARAM)", "aram_mayhem": "Einzel-Lane (ARAM: Mayhem)"},
    "es": {"top": "Carril Superior", "jungle": "Jungla", "mid": "Carril Central", "adc": "Carril Inferior (ADC)", "support": "Soporte", "aram": "Un solo carril (ARAM)", "aram_mayhem": "Un solo carril (ARAM: Mayhem)"},
    "fr": {"top": "Voie du haut", "jungle": "Jungle", "mid": "Voie du milieu", "adc": "Voie du bas (ADC)", "support": "Support", "aram": "Voie unique (ARAM)", "aram_mayhem": "Voie unique (ARAM: Mayhem)"},
    "it": {"top": "Corsia Superiore", "jungle": "Giungla", "mid": "Corsia Centrale", "adc": "Corsia Inferiore (ADC)", "support": "Supporto", "aram": "Corsia unica (ARAM)", "aram_mayhem": "Corsia unica (ARAM: Mayhem)"},
    "pt": {"top": "Rota do Topo", "jungle": "Selva", "mid": "Rota do Meio", "adc": "Atirador (ADC)", "support": "Suporte", "aram": "Rota Única (ARAM)", "aram_mayhem": "Rota Única (ARAM: Mayhem)"},
    "pl": {"top": "Góra (Top)", "jungle": "Dżungla", "mid": "Środek (Mid)", "adc": "Dół (ADC)", "support": "Wsparcie", "aram": "Jedna Aleja (ARAM)", "aram_mayhem": "Jedna Aleja (ARAM: Mayhem)"},
    "ru": {"top": "Верхняя линия", "jungle": "Лес", "mid": "Центральная линия", "adc": "Нижняя линия (ADC)", "support": "Поддержка", "aram": "Одна линия (ARAM)", "aram_mayhem": "Одна линия (ARAM: Хаос)"},
    "cs": {"top": "Horní lajna", "jungle": "Džungle", "mid": "Středová lajna", "adc": "Spodní lajna (ADC)", "support": "Podpora", "aram": "Jedna lajna (ARAM)", "aram_mayhem": "Jedna lajna (ARAM: Mayhem)"},
    "el": {"top": "Πάνω (Top)", "jungle": "Ζούγκλα", "mid": "Μέση (Mid)", "adc": "Κάτω (ADC)", "support": "Υποστήριξη", "aram": "Μονή Λωρίδα (ARAM)", "aram_mayhem": "Μονή Λωρίδα (ARAM: Mayhem)"},
    "hu": {"top": "Felső ösvény", "jungle": "Dzsungel", "mid": "Középső ösvény", "adc": "Alsó ösvény (ADC)", "support": "Támogató", "aram": "Egy ösvény (ARAM)", "aram_mayhem": "Egy ösvény (ARAM: Mayhem)"},
    "ro": {"top": "Sus (Top)", "jungle": "Junglă", "mid": "Mijloc (Mid)", "adc": "Jos (ADC)", "support": "Suport", "aram": "Un singur culoar (ARAM)", "aram_mayhem": "Un singur culoar (ARAM: Mayhem)"},
    "ar": {"top": "المسار العلوي", "jungle": "الغابة", "mid": "المسار الأوسط", "adc": "المسار السفلي (ADC)", "support": "الدعم", "aram": "مسار واحد (ARAM)", "aram_mayhem": "مسار واحد (ARAM: فوضى)"},
    "ja": {"top": "トップ", "jungle": "ジャングル", "mid": "ミッド", "adc": "ボット (ADC)", "support": "サポート", "aram": "単一レーン (ARAM)", "aram_mayhem": "単一レーン (ARAM: メイヘム)"},
    "ko": {"top": "탑", "jungle": "정글", "mid": "미드", "adc": "원딜 (ADC)", "support": "서포터", "aram": "단일 공격로 (ARAM)", "aram_mayhem": "칼바람 아수라장 (Mayhem)"},
    "zh-TW": {"top": "上路", "jungle": "打野", "mid": "中路", "adc": "下路 (ADC)", "support": "輔助", "aram": "單線 (ARAM)", "aram_mayhem": "單線 (ARAM: 大混戰)"},
    "th": {"top": "เลนบน (Top)", "jungle": "ป่า", "mid": "เลนกลาง (Mid)", "adc": "เลนล่าง (ADC)", "support": "ซัพพอร์ต", "aram": "เลนเดียว (ARAM)", "aram_mayhem": "เลนเดียว (ARAM: Mayhem)"},
    "vi": {"top": "Đường Trên", "jungle": "Đi Rừng", "mid": "Đường Giữa", "adc": "Đường Dưới (ADC)", "support": "Hỗ Trợ", "aram": "Một Đường (ARAM)", "aram_mayhem": "Một Đường (ARAM: Hỗn Loạn)"},
    "id": {"top": "Top Lane", "jungle": "Jungle", "mid": "Mid Lane", "adc": "Bot Lane (ADC)", "support": "Support", "aram": "Satu Jalur (ARAM)", "aram_mayhem": "Satu Jalur (ARAM: Mayhem)"},
}

MAP_LABELS_I18N: Dict[str, Dict[str, str]] = {
    "tr": {"sr": "Sihirdar Vadisi (5v5)", "aram": "ARAM (Sonsuz Uçurum)", "aram_mayhem": "ARAM: Mayhem (Eklentili)", "swiftplay": "Swiftplay (Hızlı Oyun)"},
    "en": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Howling Abyss)", "aram_mayhem": "ARAM: Mayhem (Augments)", "swiftplay": "Swiftplay (Fast 5v5)"},
    "de": {"sr": "Kluft der Beschwörer (5v5)", "aram": "ARAM (Heulende Schlucht)", "aram_mayhem": "ARAM: Mayhem (Augmente)", "swiftplay": "Swiftplay (Schnelles 5v5)"},
    "es": {"sr": "Grieta del Invocador (5v5)", "aram": "ARAM (Abismo de los Lamentos)", "aram_mayhem": "ARAM: Mayhem (Aumentos)", "swiftplay": "Partida Rápida (5v5)"},
    "fr": {"sr": "Faille de l'invocateur (5v5)", "aram": "ARAM (Abîme hurlant)", "aram_mayhem": "ARAM: Mayhem (Optimisations)", "swiftplay": "Partie Rapide (5v5)"},
    "it": {"sr": "Landa degli Evocatori (5v5)", "aram": "ARAM (Abisso Ululante)", "aram_mayhem": "ARAM: Mayhem (Impianti)", "swiftplay": "Partita Rapida (5v5)"},
    "pt": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Howling Abyss)", "aram_mayhem": "ARAM: Mayhem (Aprimoramentos)", "swiftplay": "Jogo Rápido (5v5)"},
    "pl": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Howling Abyss)", "aram_mayhem": "ARAM: Mayhem (Ulepszenia)", "swiftplay": "Szybka Gra (5v5)"},
    "ru": {"sr": "Ущелье призывателей (5v5)", "aram": "ARAM (Воющая бездна)", "aram_mayhem": "ARAM: Хаос (Аугментации)", "swiftplay": "Быстрая игра (5v5)"},
    "cs": {"sr": "Vyvolávačův žleb (5v5)", "aram": "ARAM (Kvílející propast)", "aram_mayhem": "ARAM: Mayhem (Augmenty)", "swiftplay": "Rychlá hra (5v5)"},
    "el": {"sr": "Φαράγγι των Επικαλεστών (5v5)", "aram": "ARAM (Μαινόμενη Άβυσσος)", "aram_mayhem": "ARAM: Mayhem (Augments)", "swiftplay": "Γρήγορο Παιχνίδι (5v5)"},
    "hu": {"sr": "Idézők szurdoka (5v5)", "aram": "ARAM (Ordító szakadék)", "aram_mayhem": "ARAM: Mayhem (Bővítmények)", "swiftplay": "Gyorsjáték (5v5)"},
    "ro": {"sr": "Riftul Invocatorului (5v5)", "aram": "ARAM (Abisul Urletelor)", "aram_mayhem": "ARAM: Mayhem (Augmente)", "swiftplay": "Joc Rapid (5v5)"},
    "ar": {"sr": "ساحة الاستدعاء (5v5)", "aram": "ARAM (الهاوية العاوية)", "aram_mayhem": "ARAM: فوضى (التحسينات)", "swiftplay": "اللعب السريع (5v5)"},
    "ja": {"sr": "サモナーズリフト (5v5)", "aram": "ARAM (ハウリングアビス)", "aram_mayhem": "ARAM: メイヘム (オーグメント)", "swiftplay": "スイフトプレイ (5v5)"},
    "ko": {"sr": "소환사의 협곡 (5v5)", "aram": "칼바람 나락 (ARAM)", "aram_mayhem": "칼바람 아수라장 (증강)", "swiftplay": "신속 대전 (5v5)"},
    "zh-TW": {"sr": "召喚峽谷 (5v5)", "aram": "隨機單中 (ARAM)", "aram_mayhem": "ARAM: 大混戰 (增幅裝置)", "swiftplay": "快速對戰 (5v5)"},
    "th": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Howling Abyss)", "aram_mayhem": "ARAM: Mayhem (Augments)", "swiftplay": "Swiftplay (5v5)"},
    "vi": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Vực Gió Hú)", "aram_mayhem": "ARAM: Hỗn Loạn (Lõi)", "swiftplay": "Đấu Nhanh (5v5)"},
    "id": {"sr": "Summoner's Rift (5v5)", "aram": "ARAM (Howling Abyss)", "aram_mayhem": "ARAM: Mayhem (Augments)", "swiftplay": "Swiftplay (5v5)"},
}

QUEST_REWARD_EN: Dict[str, str] = {
    "top": "Level 20 Cap + Bonus XP + Empowered Teleport (TP)",
    "jungle": "Primal Smite + Jungle/River Move Speed",
    "mid": "Free Tier 3 Boots + Empowered Recall",
    "adc": "Dedicated Boot Role Slot (6 Legendaries + 1 Boot = 7 Items) + Bonus Gold",
    "support": "Dedicated Control Ward Slot (40g Discount)",
    "aram": "ARAM is a single-lane map — Role Quests disabled (6 Items, Max Level 18). Mana & Sustain prioritized.",
    "aram_mayhem": "ARAM: Mayhem replaces runes with 5 Augments (Lv 1, 3, 7, 11, 15 on death); Exhaust disabled.",
}

QUEST_REWARD_TR: Dict[str, str] = {
    "top": "Seviye 20 Sınırı + İlave XP + Güçlendirilmiş Işınlan (TP)",
    "jungle": "İlkel Çarp (Primal Smite) + Orman/Nehir Hareket Hızı",
    "mid": "Ücretsiz 3. Aşama (Tier 3) Ayakkabı + Güçlendirilmiş Üsse Dönüş",
    "adc": "Ayrı Ayakkabı Rol Slotu (6 Efsanevi + 1 Ayakkabı = 7 Eşya) + Ek Altın",
    "support": "Ayrı Kontrol Totemi Slotu (40g İndirimli)",
    "aram": "ARAM tek koridorlu haritadır — Rol Görevi kapalı (6 Eşya, En Yüksek Seviye 18). Mana ve Can Yenileme önceliklidir.",
    "aram_mayhem": "ARAM: Mayhem standart rünler yerine Seviye 1, 3, 7, 11 ve 15'te ölü iken seçilen 5 kalıcı Eklenti kullanır; Bitkinlik kapalıdır.",
}

PLAYSTYLE_LABEL_TR: Dict[str, str] = {
    "burst": "Anlık Patlama (Burst / One-Shot)",
    "dps": "Sürekli Hasar (Sustained DPS)",
    "balanced": "Dengeli & Hayatta Kalma (EHP + Tempo)",
}

KIT_ARCHETYPE_EN: Dict[str, str] = {
    "İsabet Etkili (On-Hit) Büyücü / Nişancı": "On-Hit Mage / Marksman",
    "Uzak Menzilli Kontrol / Patlama Büyücüsü": "Long-Range Control / Burst Mage",
    "Yetenek Odaklı Nişancı (Spell-Caster ADC)": "Spell-Caster ADC",
    "Kritik & Sürekli Hasar Nişancısı": "Crit & Sustained DPS Marksman",
    "Yakın Dövüş AP Dövüşçü / Tank": "Melee AP Fighter / Tank",
    "Ön Saf Tankı": "Frontline Tank",
    "Hareketli AP Suikastçı": "Mobile AP Assassin",
    "Fiziksel Suikastçı / Düellocu": "AD Assassin / Skirmisher",
    "Fiziksel Dövüşçü": "AD Fighter",
    "Hibrit / Çok Yönlü Şampiyon": "Hybrid / Versatile Champion",
}

KIT_ARCHETYPE_TR: Dict[str, str] = {v: k for k, v in KIT_ARCHETYPE_EN.items()}

SHARD_SLOT_EN: Dict[str, str] = {
    "Saldırı": "Offense",
    "Esnek": "Flex",
    "Savunma": "Defense",
}
SHARD_SLOT_TR: Dict[str, str] = {v: k for k, v in SHARD_SLOT_EN.items()}

SHARD_LABEL_EN: Dict[str, str] = {
    "adaptive_force": "+9 Adaptive Force",
    "attack_speed": "+10% Attack Speed",
    "ability_haste": "+8 Ability Haste",
    "move_speed": "+2% Move Speed",
    "scaling_hp": "+10–180 Scaling HP",
    "flat_hp": "+65 Health",
    "tenacity": "+10% Tenacity & Slow Resist",
}

SHARD_LABEL_TR: Dict[str, str] = {
    "adaptive_force": "+9 Değişken Kuvvet",
    "attack_speed": "+%10 Saldırı Hızı",
    "ability_haste": "+8 Yetenek Hızı",
    "move_speed": "+%2 Hareket Hızı",
    "scaling_hp": "+10–180 Can (Seviyeye Göre)",
    "flat_hp": "+65 Sabit Can",
    "tenacity": "+%10 Sıvışma ve Yavaşlatma Direnci",
}

ADAPTATION_NOTE_EN: Dict[str, str] = {
    "Yetenek bekleme süresi / mana maliyeti arttığı için Yetenek Hızı ve Mana eşyaları önceliklendirildi.": (
        "Ability Haste and Mana items were prioritized to offset increased cooldown / mana costs."
    ),
    "İsabet (On-Hit) etkisi güçlendiği için saldırı hızı ve isabet etkili eşyalar öne çıkarıldı.": (
        "Attack speed and On-Hit items were prioritized following the On-Hit buff."
    ),
    "Saldırı menzili arttığı için sürekli hasar ve pozisyon avantajı sunan eşyalar ödüllendirildi.": (
        "Sustained DPS items were rewarded to leverage the increased attack range."
    ),
    "Yetenek Gücü (AP) oranı güçlendiği için yüksek AP ve büyü nüfuzu sinerjisi öne çıkarıldı.": (
        "High-AP and Magic Penetration synergies were boosted following the AP ratio buff."
    ),
    "Saldırı Gücü (AD) oranı güçlendiği için yüksek AD ve yetenek döngüsü eşyaları ödüllendirildi.": (
        "High-AD and Ability Haste synergies were boosted following the AD ratio buff."
    ),
    "Kalkan / dayanıklılık mekaniği güçlendiği için dengeli dizilimde hayatta kalma değeri artırıldı.": (
        "Survivability items received higher weight in balanced builds following the shield/durability buff."
    ),
}
ADAPTATION_NOTE_TR: Dict[str, str] = {v: k for k, v in ADAPTATION_NOTE_EN.items()}

SYNERGY_NOTE_TR_MAP: Dict[str, str] = {
    "Amplifies burst and dash trades alongside item penetration.": "Ani patlama/atılma hasarını eşya penetrasyonuyla katlar.",
    "Provides reliable lane and ARAM health sustain during repeated trades.": "Sürekli çatışmada/ARAM'da hayatta kalma ve can yenilenmesi sağlar.",
    "Shortens ultimate cooldown to maximize high-AP/AD ability rotations.": "Ulti bekleme süresini kısaltarak yüksek AP/AD eşya rotasyonunu sıklaştırır.",
    "Accelerates reaching expensive core item spikes earlier.": "Yüksek maliyetli çekirdek eşyalara daha erken ulaşmayı hızlandırır.",
    "Offsets missing mana in items to keep abilities flowing continuously.": "Eşya dizilimindeki mana açığını kapatarak kesintisiz yetenek kullanımı sağlar.",
    "Grants clutch takedown healing and bonus gold in extended teamfights.": "Takım savaşlarında skor sonrası hayatta kalma ve altın kazancı sunar.",
    "Stacks with Crit and On-Hit items to maximize sustained auto-attack DPS.": "Kritik/İsabet eşyalarıyla birleşerek sürekli düz vuruş DPS'ini maksimize eder.",
    "Supplements item Ability Haste for faster basic ability rotations.": "Eşyalardan gelen Yetenek Hızını tamamlayarak daha hızlı kombo döngüsü sağlar.",
    "Covers lifesteal sustain when defensive items are prioritized over Bloodthirster.": "Dizilimde can çalma eşyası bulunmadığı için sürdürülebilirlik açığını kapatır.",
    "Synergizes directly with percentage armor/magic pen against high-HP targets.": "Yüksek canlı hedeflere karşı % delme/yakma eşyalarıyla doğrudan sinerji kurar.",
    "Secures one-shot lethal thresholds against squishy targets.": "Kırılgan hedeflerde bitirici kombo (One-Shot) eşiğini garantiler.",
    "Secures laning and late-game mana sustain when items lack flat mana.": "Eşyalarda yeterli mana olmadığı için koridor ve geç oyun mana ekonomisini güvenceye alır.",
    "Axiom Arcanist boosts ultimate damage and refunds cooldown on takedowns.": "Aksiyom Üstadı ile ulti hasarını ve bekleme süresi dönüşünü doğrudan güçlendirir.",
    "Pairs with item Ability Haste for faster mid-fight spell resets.": "Eşya Yetenek Hızı ile birleşerek savaş içi yetenek sıfırlanmasını hızlandırır.",
    "Grants scaling AP/AD that multiplies alongside Rabadon or Critical Strike in 6/7-item games.": "Geç oyun 6/7 eşyalı ölçeklenmede Rabadon/Kritik çarpanlarıyla katlanan saf AP/AD verir.",
    "Amplifies item Armor and Magic Resist by a percentage to maximize durability.": "Eşyalardan gelen Zırh/MR değerlerini yüzdesel olarak artırarak dayanıklılığı katlar.",
    "Scales maximum health higher alongside HP-heavy items.": "Can veren eşyalarla birleşerek maksimum canı ölçekler.",
    "Refunds gold on every completed legendary in expensive 6/7-item builds.": "6/7 eşyalık pahalı dizilimlerde her efsanevi eşya sonrası altın iadesiyle tempoyu hızlandırır.",
    "Saves 300g on boots to accelerate your first core item completion.": "300g ayakkabı tasarrufu ile 1. çekirdek eşyaya daha erken ulaşmayı sağlar.",
    "Lowers Summoner Spell and active item cooldowns (Zhonya / Flash).": "Eşya ve sihirdar büyüsü bekleme sürelerini düşürerek Zhonya/aktif eşya sinerjisi kurar.",
    "Unlocks bonus Ability Haste and Adaptive Force from diverse item stats.": "Çok çeşitli stat içeren bu dizilimde ek Yetenek Hızı ve Değişken Kuvvet açar.",
}


def normalize_locale(lang: Optional[str]) -> Tuple[str, str, str]:
    """
    Validates and normalizes a user-requested locale string.
    Returns: (riot_locale, lang_bundle_key, llm_language_name)
    """
    if not lang:
        return "tr_TR", "tr", "Turkish"
    cleaned = lang.strip().replace("-", "_")
    if cleaned in SUPPORTED_LOCALES:
        bkey, lname = SUPPORTED_LOCALES[cleaned]
        return cleaned, bkey, lname
    lower_map = {k.lower(): k for k in SUPPORTED_LOCALES}
    if cleaned.lower() in lower_map:
        canon = lower_map[cleaned.lower()]
        bkey, lname = SUPPORTED_LOCALES[canon]
        return canon, bkey, lname
    return "tr_TR", "tr", "Turkish"


def get_ddragon_localization(version: Optional[str], lang: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Fetches localized champion, item, rune, and rune tree names from Riot Data Dragon CDN
    with RAM + Redis 24-hour caching.
    Returns None for 'tr_TR' because the primary database snapshots are stored in 'tr_TR'.
    """
    riot_locale, _, _ = normalize_locale(lang)
    if not version or riot_locale == "tr_TR":
        return None

    cache_key = f"patchdiff:i18n:{version}:{riot_locale}"
    if cache_key in _MEMORY_CACHE:
        return _MEMORY_CACHE[cache_key]

    try:
        cached_raw = redis_client.get(cache_key)
        if cached_raw:
            parsed = json.loads(cached_raw)
            _MEMORY_CACHE[cache_key] = parsed
            return parsed
    except Exception:
        pass

    base = f"{DDRAGON_CDN}/{version}/data/{riot_locale}"
    try:
        with httpx.Client(timeout=12.0) as client:
            c_resp = client.get(f"{base}/champion.json")
            i_resp = client.get(f"{base}/item.json")
            r_resp = client.get(f"{base}/runesReforged.json")
            c_resp.raise_for_status()
            i_resp.raise_for_status()
            r_resp.raise_for_status()

            champs_raw = c_resp.json().get("data") or {}
            items_raw = i_resp.json().get("data") or {}
            runes_raw = r_resp.json() or []

        champs_map = {
            k: {"name": v.get("name", k), "title": v.get("title", "")}
            for k, v in champs_raw.items()
        }
        items_map = {str(iid): v.get("name", str(iid)) for iid, v in items_raw.items()}
        trees_map: Dict[str, str] = {}
        runes_key_map: Dict[str, str] = {}
        runes_id_map: Dict[str, str] = {}

        for tree in runes_raw:
            tkey = str(tree.get("key") or "")
            tname = str(tree.get("name") or tkey)
            if tkey:
                trees_map[tkey] = tname
            for slot in tree.get("slots") or []:
                for rn in slot.get("runes") or []:
                    rkey = str(rn.get("key") or "")
                    rid = str(rn.get("id") or "")
                    rname = str(rn.get("name") or rkey)
                    if rkey:
                        runes_key_map[rkey] = rname
                    if rid:
                        runes_id_map[rid] = rname

        bundle = {
            "locale": riot_locale,
            "champions": champs_map,
            "items": items_map,
            "trees": trees_map,
            "runes": runes_key_map,
            "rune_ids": runes_id_map,
        }
        _MEMORY_CACHE[cache_key] = bundle
        try:
            redis_client.setex(cache_key, LOCALE_CACHE_TTL_SEC, json.dumps(bundle, ensure_ascii=False))
        except Exception:
            pass
        return bundle
    except Exception as exc:
        logger.warning("Failed to fetch Riot DDragon localization (%s / %s): %s", version, riot_locale, exc)
        return None


def localize_target_label(target_profile: str, lang: Optional[str]) -> str:
    _, bkey, _ = normalize_locale(lang)
    table = TARGET_LABELS_I18N.get(bkey) or TARGET_LABELS_I18N["en"]
    return table.get(target_profile, target_profile)


def localize_game_context(gc: Optional[Dict[str, Any]], lang: Optional[str]) -> Optional[Dict[str, Any]]:
    if not gc:
        return gc
    _, bkey, _ = normalize_locale(lang)

    out = dict(gc)
    map_key = str(out.get("game_map", "sr"))
    if not out.get("role_quests_enabled"):
        role_key = "aram_mayhem" if map_key == "aram_mayhem" else "aram"
    else:
        role_key = str(out.get("role", "mid"))

    role_table = ROLE_LABELS_I18N.get(bkey) or ROLE_LABELS_I18N["en"]
    map_table = MAP_LABELS_I18N.get(bkey) or MAP_LABELS_I18N["en"]
    quest_table = QUEST_REWARD_TR if bkey == "tr" else QUEST_REWARD_EN

    out["role_label"] = role_table.get(role_key, out.get("role_label"))
    out["map_label"] = map_table.get(map_key, out.get("map_label"))
    out["quest_reward"] = quest_table.get(role_key, out.get("quest_reward"))
    return out


def localize_diff_payload(
    entity_type: str,
    diff_payload: Dict[str, Any],
    lang: Optional[str],
    loc_bundle: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Localizes DB patch diff payloads into clean English or DDragon-localized labels for non-Turkish locales."""
    riot_locale, _, _ = normalize_locale(lang)
    if riot_locale == "tr_TR":
        return diff_payload

    out = copy.deepcopy(diff_payload)
    if entity_type == "champion":
        st_deltas = out.get("stat_deltas") or []
        ab_deltas = out.get("ability_deltas") or []
        mc_deltas = out.get("mechanic_deltas") or []
        for st in st_deltas:
            sname = str(st.get("stat_name", ""))
            st["stat_label"] = STAT_LABELS_EN.get(sname, split_camel_case(sname))
        for mc in mc_deltas:
            fname = str(mc.get("field_name", ""))
            mc["field_label"] = split_camel_case(fname)
            if mc.get("spell_label") and "Pasif" in str(mc["spell_label"]):
                mc["spell_label"] = str(mc["spell_label"]).replace("Pasif", "Passive")
            if mc.get("display_old") and str(mc["display_old"]).startswith("%"):
                mc["display_old"] = "/".join(
                    f"{p[1:]}%" if p.startswith("%") else p for p in str(mc["display_old"]).split("/")
                )
            if mc.get("display_new") and str(mc["display_new"]).startswith("%"):
                mc["display_new"] = "/".join(
                    f"{p[1:]}%" if p.startswith("%") else p for p in str(mc["display_new"]).split("/")
                )
        if str(out.get("summary") or "").startswith("Otomatik yama farkı"):
            parts_en: List[str] = []
            if st_deltas:
                parts_en.append(f"{len(st_deltas)} base stat(s)")
            if ab_deltas:
                slots_str = "/".join(str(a.get("slot", "")) for a in ab_deltas)
                parts_en.append(f"{len(ab_deltas)} ability ({slots_str})")
            if mc_deltas:
                uniq_spells = sorted({str(m.get("spell_name", "")) for m in mc_deltas})[:4]
                parts_en.append(f"{len(mc_deltas)} mechanic/parameter ({', '.join(uniq_spells)})")
            if parts_en:
                out["summary"] = f"Auto patch diff: {', '.join(parts_en)} updated."
    elif entity_type == "item":
        if loc_bundle and out.get("item_id"):
            out["name"] = (loc_bundle.get("items") or {}).get(str(out["item_id"]), out.get("name"))
        pchanges = out.get("passive_data_changes") or []
        parts: List[str] = []
        gc = out.get("gold_change")
        if gc:
            sign = "+" if gc.get("delta", 0) > 0 else ""
            parts.append(f"Gold {sign}{gc.get('delta')}g")
        if out.get("stat_changes"):
            parts.append(f"{len(out['stat_changes'])} stat change(s)")
        if pchanges:
            pairs = []
            for p in pchanges[:3]:
                flabel = split_camel_case(str(p.get("field_name", "")))
                p["field_label"] = flabel
                d_old = str(p.get("display_old", p.get("old_value")))
                d_new = str(p.get("display_new", p.get("new_value")))
                if d_old.startswith("%"):
                    d_old = f"{d_old[1:]}%"
                if d_new.startswith("%"):
                    d_new = f"{d_new[1:]}%"
                pairs.append(f"{flabel}: {d_old} → {d_new}")
            parts.append(f"Passive ({', '.join(pairs)})")
        if parts:
            out["summary"] = ", ".join(parts)
    elif entity_type == "rune":
        if loc_bundle:
            rkey = str(out.get("key") or "")
            rid = str(out.get("rune_id") or "")
            if rkey in (loc_bundle.get("runes") or {}):
                out["name"] = loc_bundle["runes"][rkey]
            elif rid in (loc_bundle.get("rune_ids") or {}):
                out["name"] = loc_bundle["rune_ids"][rid]
        eff_changes = out.get("effect_changes") or []
        if eff_changes:
            pairs = ", ".join(
                f"{split_camel_case(str(c['field_name']))}: {c['old_value']} → {c['new_value']}"
                for c in eff_changes[:4]
            )
            out["summary"] = f"Rune adjustment ({pairs})"
        elif out.get("changed_numbers"):
            pairs = ", ".join(f"{p['old']}->{p['new']}" for p in out["changed_numbers"][:4])
            out["summary"] = f"Rune adjustment ({pairs})"
    return out


def localize_recommend_report(
    report: Dict[str, Any],
    lang: Optional[str],
    version: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Translates champion, item, rune, role, map, gameplay archetype, playstyle, and stat shard
    labels inside a MetaShiftAnalyzer report into the requested official LoL locale.
    """
    riot_locale, bkey, _ = normalize_locale(lang)
    out = copy.deepcopy(report)

    out["game_context"] = localize_game_context(out.get("game_context"), riot_locale)

    if riot_locale == "tr_TR":
        # Localize internal pure-English engine strings into Turkish for tr_TR users
        prof = out.get("profile")
        if isinstance(prof, dict):
            ka = prof.get("kit_archetype_label")
            if ka in KIT_ARCHETYPE_TR:
                prof["kit_archetype_label"] = KIT_ARCHETYPE_TR[ka]
            ps = prof.get("patch_signals")
            if isinstance(ps, dict) and ps.get("adaptation_notes"):
                ps["adaptation_notes"] = [
                    ADAPTATION_NOTE_TR.get(n, n) for n in ps["adaptation_notes"]
                ]

        # Ensure rune diffs / synergetic notes generated by the pure-English engine are friendly Turkish
        from app.services.locale_service import _localize_tr_rune_page  # local helper below

        base = out.get("old_meta_baseline")
        if isinstance(base, dict):
            _localize_tr_rune_page(base.get("rune_page"))

        for var in out.get("variations") or []:
            style = str(var.get("playstyle") or "")
            if style in PLAYSTYLE_LABEL_TR:
                var["playstyle_label"] = PLAYSTYLE_LABEL_TR[style]
            _localize_tr_rune_page(var.get("rune_page"))
            ma = var.get("mayhem_augments")
            if isinstance(ma, dict):
                from app.engine.mayhem_augment_engine import VERIFIED_MAYHEM_AUGMENTS
                tr_by_id = {a["augment_id"]: a for a in VERIFIED_MAYHEM_AUGMENTS}
                ma["rules_note"] = QUEST_REWARD_TR["aram_mayhem"]
                for sl in ma.get("slots") or []:
                    ref = tr_by_id.get(sl.get("augment_id"))
                    if ref:
                        sl["name"] = ref["name_tr"]
                        sl["reason"] = ref["reason_tr"]

        lp = out.get("lane_plan")
        if isinstance(lp, dict):
            starter_tr_names = {
                "1055": "Doran'ın Kılıcı",
                "1054": "Doran'ın Kalkanı",
                "1056": "Doran'ın Yüzüğü",
                "3070": "Tanrıça'nın Gözyaşı",
                "3865": "Dünya Atlası",
                "1101": "Közpençe Yavrusu",
                "1102": "Yelgezer Yavrusu",
                "1103": "Yosunboğan Fidanı",
                "2051": "Muhafız Boynuzu",
                "3112": "Muhafız Küresi",
                "3184": "Muhafız Çekici",
            }
            sid = str(lp.get("starter_item_id") or "")
            if sid in starter_tr_names:
                lp["starter_name"] = starter_tr_names[sid]

        _localize_pivot_and_traps(out, bkey="tr", items_map={})
        _localize_coach_blueprint(out, bkey="tr", items_map={}, champs_map={}, runes_map={})
        return out

    ver = version or out.get("to_version")
    loc = get_ddragon_localization(ver, riot_locale) or {}
    items_map = loc.get("items") or {}
    champs_map = loc.get("champions") or {}
    trees_map = loc.get("trees") or {}
    runes_map = loc.get("runes") or {}
    rune_ids_map = loc.get("rune_ids") or {}

    ckey = out.get("champion_key")
    if ckey and ckey in champs_map:
        out["champion_name"] = champs_map[ckey].get("name", out.get("champion_name"))

    prof = out.get("profile")
    if isinstance(prof, dict):
        ka = prof.get("kit_archetype_label")
        if ka in KIT_ARCHETYPE_EN:
            prof["kit_archetype_label"] = KIT_ARCHETYPE_EN[ka]
        ps = prof.get("patch_signals")
        if isinstance(ps, dict) and ps.get("adaptation_notes"):
            ps["adaptation_notes"] = [
                ADAPTATION_NOTE_EN.get(n, n) for n in ps["adaptation_notes"]
            ]

    def _loc_rune_entry(entry: Dict[str, Any]) -> None:
        rkey = str(entry.get("key") or "")
        rid = str(entry.get("rune_id") or "")
        if rkey in runes_map:
            entry["name"] = runes_map[rkey]
        elif rid in rune_ids_map:
            entry["name"] = rune_ids_map[rid]

    def _loc_rune_page(rp: Optional[Dict[str, Any]]) -> None:
        if not isinstance(rp, dict):
            return
        pt = rp.get("primary_tree")
        if isinstance(pt, dict):
            if pt.get("key") in trees_map:
                pt["name"] = trees_map[pt["key"]]
            if isinstance(pt.get("keystone"), dict):
                _loc_rune_entry(pt["keystone"])
            for r in pt.get("runes") or []:
                _loc_rune_entry(r)
        st = rp.get("secondary_tree")
        if isinstance(st, dict):
            if st.get("key") in trees_map:
                st["name"] = trees_map[st["key"]]
            for r in st.get("runes") or []:
                _loc_rune_entry(r)
        for sh in rp.get("stat_shards") or []:
            if sh.get("slot") in SHARD_SLOT_EN:
                sh["slot"] = SHARD_SLOT_EN[sh["slot"]]
            if sh.get("key") in SHARD_LABEL_EN:
                sh["label"] = SHARD_LABEL_EN[sh["key"]]

    base = out.get("old_meta_baseline")
    if isinstance(base, dict):
        for it in base.get("items") or []:
            iid = str(it.get("item_id") or "")
            if iid in items_map:
                it["name"] = items_map[iid]
        ks = base.get("keystone")
        if isinstance(ks, dict) and ks.get("key") in runes_map:
            ks["label"] = runes_map[ks["key"]]
        _loc_rune_page(base.get("rune_page"))

    for var in out.get("variations") or []:
        for it in var.get("items") or []:
            iid = str(it.get("item_id") or "")
            if iid in items_map:
                it["name"] = items_map[iid]
        ks = var.get("keystone")
        if isinstance(ks, dict):
            if ks.get("key") in runes_map:
                ks["label"] = runes_map[ks["key"]]
            pt_key = ((var.get("rune_page") or {}).get("primary_tree") or {}).get("key")
            if pt_key in trees_map:
                ks["tree"] = trees_map[pt_key]
        _loc_rune_page(var.get("rune_page"))
        ma = var.get("mayhem_augments")
        if isinstance(ma, dict):
            from app.engine.mayhem_augment_engine import VERIFIED_MAYHEM_AUGMENTS
            ref_by_id = {a["augment_id"]: a for a in VERIFIED_MAYHEM_AUGMENTS}
            ma["rules_note"] = QUEST_REWARD_EN["aram_mayhem"]
            for sl in ma.get("slots") or []:
                ref = ref_by_id.get(sl.get("augment_id"))
                if ref:
                    sl["name"] = ref["name_en"]
                    sl["reason"] = ref["reason_en"]

    lp = out.get("lane_plan")
    if isinstance(lp, dict):
        sid = str(lp.get("starter_item_id") or "")
        if sid in items_map:
            lp["starter_name"] = items_map[sid]

    _localize_pivot_and_traps(out, bkey=bkey, items_map=items_map)
    _localize_coach_blueprint(out, bkey=bkey, items_map=items_map, champs_map=champs_map, runes_map=runes_map)
    return out


def _localize_tr_rune_page(rp: Optional[Dict[str, Any]]) -> None:
    """Translates English Stat Shard labels and synergy notes to Turkish for 'tr_TR' responses."""
    if not isinstance(rp, dict):
        return
    for sh in rp.get("stat_shards") or []:
        if sh.get("slot") in SHARD_SLOT_TR:
            sh["slot"] = SHARD_SLOT_TR[sh["slot"]]
        if sh.get("key") in SHARD_LABEL_TR:
            sh["label"] = SHARD_LABEL_TR[sh["key"]]
    notes = rp.get("synergy_notes")
    if isinstance(notes, list) and notes:
        localized_notes: List[str] = []
        for note in notes:
            if ":" in note:
                rname, rest = note.split(":", 1)
                tr_rest = SYNERGY_NOTE_TR_MAP.get(rest.strip(), rest.strip())
                localized_notes.append(f"{rname.strip()}: {tr_rest}")
            else:
                localized_notes.append(SYNERGY_NOTE_TR_MAP.get(note, note))
        rp["synergy_notes"] = localized_notes


ZERO_DAY_VERDICT_LABELS: Dict[str, Dict[str, str]] = {
    "tr": {
        "MODE_SPECIFIC_TRAP": "Farklı Mod Değişikliği (SR Etkisi Yok)",
        "TRAP_BUFF_NET_NERF": "Tuzak Buff (Ekosistemde Net Zayıflama)",
        "HIDDEN_NET_BUFF": "Gizli Net Güçlenme (Nerfe Rağmen Artı)",
        "PLACEBO_BUFF": "Plasebo Buff (< +%1 Gerçek Etki)",
        "PAPER_TIGER_NERF": "Kâğıt Üstü Nerf (< %1 Kombo Kaybı)",
        "CONFIRMED_POWER_SPIKE": "Doğrulanmış Güç Patlaması",
        "CONFIRMED_HEAVY_NERF": "Doğrulanmış Ağır Nerf",
        "VERIFIED_BUFF": "Doğrulanmış Net Buff",
        "VERIFIED_NERF": "Doğrulanmış Net Nerf",
        "NEUTRAL_ADJUSTMENT": "Dengeli / Nötr Düzenleme",
    },
    "en": {
        "MODE_SPECIFIC_TRAP": "Mode-Only Adjustment (No SR Impact)",
        "TRAP_BUFF_NET_NERF": "Trap Buff (Net Ecosystem Nerf)",
        "HIDDEN_NET_BUFF": "Hidden Net Buff (Despite Patch Nerf)",
        "PLACEBO_BUFF": "Placebo Buff (< +1% Combat Impact)",
        "PAPER_TIGER_NERF": "Paper-Tiger Nerf (< 1% Full-Combo Loss)",
        "CONFIRMED_POWER_SPIKE": "Confirmed Power Spike",
        "CONFIRMED_HEAVY_NERF": "Confirmed Heavy Nerf",
        "VERIFIED_BUFF": "Verified Net Buff",
        "VERIFIED_NERF": "Verified Net Nerf",
        "NEUTRAL_ADJUSTMENT": "Neutral Adjustment",
    },
    "de": {
        "MODE_SPECIFIC_TRAP": "Modus-spezifische Änderung (Kein SR-Einfluss)",
        "TRAP_BUFF_NET_NERF": "Fallen-Buff (Netto-Ökosystem-Nerf)",
        "HIDDEN_NET_BUFF": "Versteckter Netto-Buff (Trotz Nerf)",
        "PLACEBO_BUFF": "Placebo-Buff (< +1% Kampfwirkung)",
        "PAPER_TIGER_NERF": "Papiertiger-Nerf (< 1% Kombo-Verlust)",
        "CONFIRMED_POWER_SPIKE": "Bestätigter Power-Spike",
        "CONFIRMED_HEAVY_NERF": "Bestätigter Starker Nerf",
        "VERIFIED_BUFF": "Bestätigter Netto-Buff",
        "VERIFIED_NERF": "Bestätigter Netto-Nerf",
        "NEUTRAL_ADJUSTMENT": "Neutrale Anpassung",
    },
    "es": {
        "MODE_SPECIFIC_TRAP": "Cambio Exclusivo de Otro Modo",
        "TRAP_BUFF_NET_NERF": "Buff Trampa (Nerf Neto de Ecosistema)",
        "HIDDEN_NET_BUFF": "Buff Neto Oculto (Pese al Nerf)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% Impacto Real)",
        "PAPER_TIGER_NERF": "Nerf de Papel (< 1% Pérdida de Combo)",
        "CONFIRMED_POWER_SPIKE": "Pico de Poder Confirmado",
        "CONFIRMED_HEAVY_NERF": "Nerf Fuerte Confirmado",
        "VERIFIED_BUFF": "Buff Neto Verificado",
        "VERIFIED_NERF": "Nerf Neto Verificado",
        "NEUTRAL_ADJUSTMENT": "Ajuste Neutral",
    },
    "fr": {
        "MODE_SPECIFIC_TRAP": "Ajustement Spécifique à un Autre Mode",
        "TRAP_BUFF_NET_NERF": "Buff Piège (Nerf Net d'Écosystème)",
        "HIDDEN_NET_BUFF": "Buff Net Caché (Malgré le Nerf)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% d'Impact Réel)",
        "PAPER_TIGER_NERF": "Nerf en Papier (< 1% Perte de Combo)",
        "CONFIRMED_POWER_SPIKE": "Pic de Puissance Confirmé",
        "CONFIRMED_HEAVY_NERF": "Gros Nerf Confirmé",
        "VERIFIED_BUFF": "Buff Net Vérifié",
        "VERIFIED_NERF": "Nerf Net Vérifié",
        "NEUTRAL_ADJUSTMENT": "Ajustement Neutre",
    },
    "it": {
        "MODE_SPECIFIC_TRAP": "Modifica Specifica per Altra Modalità",
        "TRAP_BUFF_NET_NERF": "Buff Trappola (Nerf Netto)",
        "HIDDEN_NET_BUFF": "Buff Netto Nascosto (Nonostante il Nerf)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% Impatto Reale)",
        "PAPER_TIGER_NERF": "Nerf Apparente (< 1% Perdita Combo)",
        "CONFIRMED_POWER_SPIKE": "Picco di Potenza Confermato",
        "CONFIRMED_HEAVY_NERF": "Nerf Pesante Confermato",
        "VERIFIED_BUFF": "Buff Netto Verificato",
        "VERIFIED_NERF": "Nerf Netto Verificato",
        "NEUTRAL_ADJUSTMENT": "Aggiustamento Neutro",
    },
    "pt": {
        "MODE_SPECIFIC_TRAP": "Ajuste Exclusivo de Outro Modo",
        "TRAP_BUFF_NET_NERF": "Buff Armadilha (Nerf Líquido)",
        "HIDDEN_NET_BUFF": "Buff Líquido Oculto (Apesar do Nerf)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% Impacto Real)",
        "PAPER_TIGER_NERF": "Nerf no Papel (< 1% Perda de Combo)",
        "CONFIRMED_POWER_SPIKE": "Pico de Poder Confirmado",
        "CONFIRMED_HEAVY_NERF": "Nerf Pesado Confirmado",
        "VERIFIED_BUFF": "Buff Líquido Verificado",
        "VERIFIED_NERF": "Nerf Líquido Verificado",
        "NEUTRAL_ADJUSTMENT": "Ajuste Neutro",
    },
    "pl": {
        "MODE_SPECIFIC_TRAP": "Zmiana Tylko dla Innego Trybu",
        "TRAP_BUFF_NET_NERF": "Buff-Pułapka (Netto Osłabienie)",
        "HIDDEN_NET_BUFF": "Ukryty Netto Buff (Mimo Nerfa)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% Wpływu)",
        "PAPER_TIGER_NERF": "Papierowy Nerf (< 1% Straty Kombo)",
        "CONFIRMED_POWER_SPIKE": "Potwierdzony Skok Mocy",
        "CONFIRMED_HEAVY_NERF": "Potwierdzony Mocny Nerf",
        "VERIFIED_BUFF": "Potwierdzony Netto Buff",
        "VERIFIED_NERF": "Potwierdzony Netto Nerf",
        "NEUTRAL_ADJUSTMENT": "Neutralna Zmiana",
    },
    "ru": {
        "MODE_SPECIFIC_TRAP": "Правка только для другого режима",
        "TRAP_BUFF_NET_NERF": "Ловушка-бафф (итоговое ослабление)",
        "HIDDEN_NET_BUFF": "Скрытый бафф (вопреки нерфу)",
        "PLACEBO_BUFF": "Бафф-плацебо (< +1% в бою)",
        "PAPER_TIGER_NERF": "Бумажный нерф (< 1% потери комбо)",
        "CONFIRMED_POWER_SPIKE": "Подтверждённый скачок силы",
        "CONFIRMED_HEAVY_NERF": "Подтверждённый сильный нерф",
        "VERIFIED_BUFF": "Подтверждённый бафф",
        "VERIFIED_NERF": "Подтверждённый нерф",
        "NEUTRAL_ADJUSTMENT": "Нейтральная правка",
    },
    "cs": {
        "MODE_SPECIFIC_TRAP": "Úprava jen pro jiný herní režim",
        "TRAP_BUFF_NET_NERF": "Past-buff (čisté oslabení)",
        "HIDDEN_NET_BUFF": "Skrytý čistý buff (navzdory nerfu)",
        "PLACEBO_BUFF": "Placebo buff (< +1% dopad)",
        "PAPER_TIGER_NERF": "Papírový nerf (< 1% ztráta komba)",
        "CONFIRMED_POWER_SPIKE": "Potvrzený nárůst síly",
        "CONFIRMED_HEAVY_NERF": "Potvrzený silný nerf",
        "VERIFIED_BUFF": "Ověřený čistý buff",
        "VERIFIED_NERF": "Ověřený čistý nerf",
        "NEUTRAL_ADJUSTMENT": "Neutrální úprava",
    },
    "el": {
        "MODE_SPECIFIC_TRAP": "Αλλαγή μόνο για άλλη λειτουργία",
        "TRAP_BUFF_NET_NERF": "Παγίδα Buff (Καθαρή Αποδυνάμωση)",
        "HIDDEN_NET_BUFF": "Κρυφό Καθαρό Buff (Παρά το Nerf)",
        "PLACEBO_BUFF": "Εικονικό Buff (< +1% Επίδραση)",
        "PAPER_TIGER_NERF": "Χάρτινο Nerf (< 1% Απώλεια)",
        "CONFIRMED_POWER_SPIKE": "Επιβεβαιωμένο Power Spike",
        "CONFIRMED_HEAVY_NERF": "Επιβεβαιωμένο Βαρύ Nerf",
        "VERIFIED_BUFF": "Επιβεβαιωμένο Buff",
        "VERIFIED_NERF": "Επιβεβαιωμένο Nerf",
        "NEUTRAL_ADJUSTMENT": "Ουδέτερη Ρύθμιση",
    },
    "hu": {
        "MODE_SPECIFIC_TRAP": "Más játékmódra vonatkozó módosítás",
        "TRAP_BUFF_NET_NERF": "Csapda Buff (Nettó Gyengülés)",
        "HIDDEN_NET_BUFF": "Rejtett Nettó Buff (Nerf Ellenére)",
        "PLACEBO_BUFF": "Placebo Buff (< +1% Harci Hatás)",
        "PAPER_TIGER_NERF": "Papír Nerf (< 1% Kombó Veszteség)",
        "CONFIRMED_POWER_SPIKE": "Igazolt Erőlöket",
        "CONFIRMED_HEAVY_NERF": "Igazolt Erős Nerf",
        "VERIFIED_BUFF": "Igazolt Nettó Buff",
        "VERIFIED_NERF": "Igazolt Nettó Nerf",
        "NEUTRAL_ADJUSTMENT": "Semleges Módosítás",
    },
    "ro": {
        "MODE_SPECIFIC_TRAP": "Modificare exclusivă altui mod",
        "TRAP_BUFF_NET_NERF": "Buff Capcană (Nerf Net)",
        "HIDDEN_NET_BUFF": "Buff Net Ascuns (În Ciuda Nerfului)",
        "PLACEBO_BUFF": "Buff Placebo (< +1% Impact)",
        "PAPER_TIGER_NERF": "Nerf Pe Hârtie (< 1% Pierdere)",
        "CONFIRMED_POWER_SPIKE": "Creștere Confirmată de Putere",
        "CONFIRMED_HEAVY_NERF": "Nerf Puternic Confirmat",
        "VERIFIED_BUFF": "Buff Net Verificat",
        "VERIFIED_NERF": "Nerf Net Verificat",
        "NEUTRAL_ADJUSTMENT": "Ajustare Neutră",
    },
    "ar": {
        "MODE_SPECIFIC_TRAP": "تعديل خاص بنمط آخر",
        "TRAP_BUFF_NET_NERF": "تعزيز خادع (انخفاض فعلي)",
        "HIDDEN_NET_BUFF": "تعزيز خفي رغم الإضعاف",
        "PLACEBO_BUFF": "تعزيز شكلي (< +1% تأثير قتالي)",
        "PAPER_TIGER_NERF": "إضعاف ورقي (< 1% خسارة ضرر)",
        "CONFIRMED_POWER_SPIKE": "قفزة قوة مؤكدة",
        "CONFIRMED_HEAVY_NERF": "إضعاف قوي مؤكد",
        "VERIFIED_BUFF": "تعزيز فعلي مؤكد",
        "VERIFIED_NERF": "إضعاف فعلي مؤكد",
        "NEUTRAL_ADJUSTMENT": "تعديل متوازن",
    },
    "ja": {
        "MODE_SPECIFIC_TRAP": "他モード専用調整 (SR影響なし)",
        "TRAP_BUFF_NET_NERF": "罠バフ (環境トータル弱体化)",
        "HIDDEN_NET_BUFF": "隠れ実質バフ (ナーフ下でも強化)",
        "PLACEBO_BUFF": "プラセボバフ (+1%未満の影響)",
        "PAPER_TIGER_NERF": "見かけナーフ (1%未満の損失)",
        "CONFIRMED_POWER_SPIKE": "確実なパワースパイク",
        "CONFIRMED_HEAVY_NERF": "確実な大幅ナーフ",
        "VERIFIED_BUFF": "実質バフ確認済み",
        "VERIFIED_NERF": "実質ナーフ確認済み",
        "NEUTRAL_ADJUSTMENT": "中立的な調整",
    },
    "ko": {
        "MODE_SPECIFIC_TRAP": "타 모드 전용 변경 (소환사의 협곡 무영향)",
        "TRAP_BUFF_NET_NERF": "함정 버프 (아이템/룬 포함 실질 너프)",
        "HIDDEN_NET_BUFF": "숨은 실질 버프 (너프에도 순상승)",
        "PLACEBO_BUFF": "플라시보 버프 (실전 +1% 미만)",
        "PAPER_TIGER_NERF": "종이호랑이 너프 (1% 미만 손실)",
        "CONFIRMED_POWER_SPIKE": "검증된 파워 스파이크",
        "CONFIRMED_HEAVY_NERF": "검증된 대형 너프",
        "VERIFIED_BUFF": "검증된 순수 버프",
        "VERIFIED_NERF": "검증된 순수 너프",
        "NEUTRAL_ADJUSTMENT": "중립적 조정",
    },
    "zh-TW": {
        "MODE_SPECIFIC_TRAP": "其他模式專屬調整 (對峽谷無影響)",
        "TRAP_BUFF_NET_NERF": "陷阱強化 (生態系淨削弱)",
        "HIDDEN_NET_BUFF": "隱藏淨強化 (削弱後仍提升)",
        "PLACEBO_BUFF": "安慰劑強化 (< +1% 實戰影響)",
        "PAPER_TIGER_NERF": "紙老虎削弱 (< 1% 連招損失)",
        "CONFIRMED_POWER_SPIKE": "確認強勢期躍升",
        "CONFIRMED_HEAVY_NERF": "確認重度削弱",
        "VERIFIED_BUFF": "已驗證淨強化",
        "VERIFIED_NERF": "已驗證淨削弱",
        "NEUTRAL_ADJUSTMENT": "中性調整",
    },
    "th": {
        "MODE_SPECIFIC_TRAP": "ปรับเฉพาะโหมดอื่น (ไม่กระทบ SR)",
        "TRAP_BUFF_NET_NERF": "บัฟหลอก (สุทธิอ่อนแอลง)",
        "HIDDEN_NET_BUFF": "บัฟแฝงสุทธิ (แม้โดนเนิร์ฟ)",
        "PLACEBO_BUFF": "บัฟจางมาก (ผลลัพธ์ < +1%)",
        "PAPER_TIGER_NERF": "เนิร์ฟแค่บนกระดาษ (ลด < 1%)",
        "CONFIRMED_POWER_SPIKE": "ยืนยันพลังพุ่งสูงขึ้น",
        "CONFIRMED_HEAVY_NERF": "ยืนยันเนิร์ฟหนัก",
        "VERIFIED_BUFF": "ยืนยันบัฟจริง",
        "VERIFIED_NERF": "ยืนยันเนิร์ฟจริง",
        "NEUTRAL_ADJUSTMENT": "ปรับสมดุลกลาง",
    },
    "vi": {
        "MODE_SPECIFIC_TRAP": "Chỉnh sửa riêng cho chế độ khác",
        "TRAP_BUFF_NET_NERF": "Buff Bẫy (Giảm sức mạnh ròng)",
        "HIDDEN_NET_BUFF": "Buff Ngầm Thực Tế (Dù bị Nerf)",
        "PLACEBO_BUFF": "Buff Tượng Trưng (< +1% Thực Chiến)",
        "PAPER_TIGER_NERF": "Nerf Trên Giấy (< 1% Tổn Thất)",
        "CONFIRMED_POWER_SPIKE": "Xác Nhận Đột Biến Sức Mạnh",
        "CONFIRMED_HEAVY_NERF": "Xác Nhận Giảm Sức Mạnh Nặng",
        "VERIFIED_BUFF": "Xác Nhận Tăng Sức Mạnh",
        "VERIFIED_NERF": "Xác Nhận Giảm Sức Mạnh",
        "NEUTRAL_ADJUSTMENT": "Điều Chỉnh Cân Bằng",
    },
    "id": {
        "MODE_SPECIFIC_TRAP": "Khusus Mode Lain (Tanpa Efek SR)",
        "TRAP_BUFF_NET_NERF": "Buff Jebakan (Net Ekosistem Nerf)",
        "HIDDEN_NET_BUFF": "Buff Tersembunyi (Meski Kena Nerf)",
        "PLACEBO_BUFF": "Buff Plasebo (< +1% Dampak Nyata)",
        "PAPER_TIGER_NERF": "Nerf di Atas Kertas (< 1% Rugi)",
        "CONFIRMED_POWER_SPIKE": "Lonjakan Kekuatan Terkonfirmasi",
        "CONFIRMED_HEAVY_NERF": "Nerf Berat Terkonfirmasi",
        "VERIFIED_BUFF": "Buff Bersih Terverifikasi",
        "VERIFIED_NERF": "Nerf Bersih Terverifikasi",
        "NEUTRAL_ADJUSTMENT": "Penyesuaian Netral",
    },
}

ZERO_DAY_SHARE_I18N: Dict[str, Dict[str, str]] = {
    "tr": {
        "headline": "LoL {patch} — 0. Dakika Meta Kâhini & Yama Efsane Çürütücü",
        "subtitle": "Maç verisi oluşmadan {count} şampiyonun deterministik taraması ({from_patch} → {patch})",
    },
    "en": {
        "headline": "LoL {patch} — Zero-Day Meta Oracle & Patch Mythbuster",
        "subtitle": "Deterministic scan of {count} champions ({from_patch} → {patch}) before Day-1 match data",
    },
    "de": {
        "headline": "LoL {patch} — Zero-Day Meta-Orakel & Patch-Mythbuster",
        "subtitle": "Deterministischer Scan von {count} Champions ({from_patch} → {patch}) ab Minute Null",
    },
    "es": {
        "headline": "LoL {patch} — Oráculo Meta Día Cero y Cazador de Mitos",
        "subtitle": "Análisis determinista de {count} campeones ({from_patch} → {patch}) desde el minuto cero",
    },
    "fr": {
        "headline": "LoL {patch} — Oracle Méta Jour Zéro & Mythbuster",
        "subtitle": "Analyse déterministe de {count} champions ({from_patch} → {patch}) dès la sortie du patch",
    },
    "it": {
        "headline": "LoL {patch} — Oracolo Meta Giorno Zero & Mythbuster",
        "subtitle": "Scansione deterministica di {count} campioni ({from_patch} → {patch}) al minuto zero",
    },
    "pt": {
        "headline": "LoL {patch} — Oráculo Meta Dia Zero & Caça-Mitos",
        "subtitle": "Varredura determinística de {count} campeões ({from_patch} → {patch}) antes dos primeiros jogos",
    },
    "pl": {
        "headline": "LoL {patch} — Wyrocznia Meta Dnia Zero & Pogromca Mitów",
        "subtitle": "Deterministyczny skan {count} bohaterów ({from_patch} → {patch}) w zerowej minucie patcha",
    },
    "ru": {
        "headline": "LoL {patch} — Мета-оракул нулевого дня и разрушитель мифов",
        "subtitle": "Детерминированный расчёт {count} чемпионов ({from_patch} → {patch}) до выхода статистики матчей",
    },
    "cs": {
        "headline": "LoL {patch} — Meta Orákulum Dne Nula & Bořič Mýtů",
        "subtitle": "Deterministický sken {count} šampionů ({from_patch} → {patch}) před prvními daty ze zápasů",
    },
    "el": {
        "headline": "LoL {patch} — Μαντείο Meta Ημέρας Μηδέν & Mythbuster",
        "subtitle": "Μαθηματική σάρωση {count} ηρώων ({from_patch} → {patch}) πριν τα πρώτα στατιστικά",
    },
    "hu": {
        "headline": "LoL {patch} — Nulladik Napi Meta Jós & Mítoszromboló",
        "subtitle": "{count} hős determinisztikus elemzése ({from_patch} → {patch}) meccsadatok előtt",
    },
    "ro": {
        "headline": "LoL {patch} — Oracol Meta Ziua Zero & Mythbuster",
        "subtitle": "Scanare deterministă pentru {count} campioni ({from_patch} → {patch}) înainte de datele live",
    },
    "ar": {
        "headline": "LoL {patch} — عرّاف الميتا في الدقيقة الصفر وكاشف الأساطير",
        "subtitle": "فحص حسابي حتمي لـ {count} بطل ({from_patch} → {patch}) قبل صدور إحصائيات المباريات",
    },
    "ja": {
        "headline": "LoL {patch} — ゼロデイ・メタ予言者 & パッチ神話検証",
        "subtitle": "試合統計が出る前に全 {count} チャンピオン ({from_patch} → {patch}) を数理スキャン",
    },
    "ko": {
        "headline": "LoL {patch} — 0분 차 메타 예언자 & 패치 팩트체커",
        "subtitle": "전적 데이터 집계 전 챔피언 {count}명 ({from_patch} → {patch}) 수학적 전수 스캔",
    },
    "zh-TW": {
        "headline": "LoL {patch} — 零時差 Meta 先知 & 更新謠言終結者",
        "subtitle": "於對戰統計生成前完成 {count} 位英雄 ({from_patch} → {patch}) 的確定性數學掃描",
    },
    "th": {
        "headline": "LoL {patch} — พยากรณ์เมต้านาทีที่ศูนย์ & จับผิดแพตช์",
        "subtitle": "สแกนคณิตศาสตร์ {count} แชมเปี้ยน ({from_patch} → {patch}) ก่อนมีสถิติจริง",
    },
    "vi": {
        "headline": "LoL {patch} — Nhà Tiên Tri Meta Phút 0 & Giải Mã Bản Vá",
        "subtitle": "Quét toán học toàn bộ {count} tướng ({from_patch} → {patch}) trước khi có dữ liệu trận đấu",
    },
    "id": {
        "headline": "LoL {patch} — Peramal Meta Hari-0 & Pembongkar Mitos Patch",
        "subtitle": "Pemindaian deterministik {count} champion ({from_patch} → {patch}) sebelum data pertandingan tersedia",
    },
}

ZERO_DAY_SUMMARY_TR: Dict[str, str] = {
    "MODE_SPECIFIC_TRAP": "Resmi değişiklik yalnızca yan modda (ör. Arena); bu haritadaki net etki {score:+.2f}%.",
    "TRAP_BUFF_NET_NERF": "Tuzak Buff: Şampiyon güçlendirilmiş görünse de çekirdek eşya/rün kayıplarıyla net gücü {score:+.2f}% düştü.",
    "HIDDEN_NET_BUFF": "Gizli Net Güçlenme: Zayıflatılmış görünse de eşya/ekosistem artışıyla net gücü {score:+.2f}% oldu.",
    "PLACEBO_BUFF": "Plasebo Buff: Kâğıt üzerinde buff sayılıyor ancak tam dizilimde etkisi yalnızca {score:+.2f}%.",
    "PAPER_TIGER_NERF": "Kâğıt Üstü Nerf: Korkutucu görünse de tam kombo/DPS üzerindeki gerçek kaybı yalnızca {score:+.2f}%.",
    "CONFIRMED_POWER_SPIKE": "Doğrulanmış Güç Patlaması: Tam dizilim simülasyonunda {score:+.2f}% net güç artışı.",
    "CONFIRMED_HEAVY_NERF": "Doğrulanmış Ağır Nerf: Tam dizilim simülasyonunda {score:+.2f}% belirgin güç düşüşü.",
    "VERIFIED_BUFF": "Doğrulanmış Net Buff: Ölçülebilir {score:+.2f}% gerçek çatışma artışı.",
    "VERIFIED_NERF": "Doğrulanmış Net Nerf: Ölçülebilir {score:+.2f}% gerçek çatışma düşüşü.",
    "NEUTRAL_ADJUSTMENT": "Dengeli / Nötr Düzenleme: Gerçek çatışma değişimi {score:+.2f}%.",
}


def localize_zero_day_radar(
    radar: Dict[str, Any],
    lang: Optional[str],
    version: Optional[str] = None,
) -> Dict[str, Any]:
    """Translates Zero-Day Meta Oracle buckets, verdicts, items, runes, and share card across all 25 LoL locales."""
    riot_locale, bkey, _ = normalize_locale(lang)
    out = copy.deepcopy(radar)

    ver = version or out.get("to_version")
    loc = get_ddragon_localization(ver, riot_locale) or {}
    champs_map = loc.get("champions") or {}
    items_map = loc.get("items") or {}
    runes_map = loc.get("runes") or {}
    rune_ids_map = loc.get("rune_ids") or {}

    verdict_bundle = ZERO_DAY_VERDICT_LABELS.get(bkey, ZERO_DAY_VERDICT_LABELS["en"])
    role_bundle = ROLE_LABELS_I18N.get(bkey, ROLE_LABELS_I18N["en"])
    share_bundle = ZERO_DAY_SHARE_I18N.get(bkey, ZERO_DAY_SHARE_I18N["en"])

    def _loc_entry(entry: Optional[Dict[str, Any]]) -> None:
        if not isinstance(entry, dict):
            return
        ckey = entry.get("champion_key")
        if ckey and ckey in champs_map:
            entry["champion_name"] = champs_map[ckey].get("name", entry.get("champion_name"))

        rkey = str(entry.get("role") or "")
        if rkey in role_bundle:
            entry["role_label"] = role_bundle[rkey]

        ka = entry.get("kit_archetype_label")
        if isinstance(ka, str):
            if bkey == "tr":
                entry["kit_archetype_label"] = KIT_ARCHETYPE_TR.get(ka, ka)
            else:
                entry["kit_archetype_label"] = KIT_ARCHETYPE_EN.get(ka, ka)

        for it in entry.get("core_items") or []:
            iid = str(it.get("item_id") or "")
            if iid in items_map:
                it["name"] = items_map[iid]

        for cat in entry.get("catalysts") or []:
            ctype = cat.get("entity_type")
            ekey = str(cat.get("entity_key") or "")
            if ctype == "item" and ekey in items_map:
                cat["entity_name"] = items_map[ekey]
            elif ctype == "rune":
                if ekey in runes_map:
                    cat["entity_name"] = runes_map[ekey]
                elif ekey in rune_ids_map:
                    cat["entity_name"] = rune_ids_map[ekey]

        vcode = entry.get("verdict_code")
        if isinstance(vcode, str) and vcode in verdict_bundle:
            entry["verdict_label"] = verdict_bundle[vcode]
            score = float(entry.get("power_shift_score", 0.0))
            if bkey == "tr" and vcode in ZERO_DAY_SUMMARY_TR:
                entry["verdict_summary"] = ZERO_DAY_SUMMARY_TR[vcode].format(score=score)
            elif bkey != "en":
                entry["verdict_summary"] = f"{verdict_bundle[vcode]} ({score:+.2f}%)"

    for bucket_key in ("hidden_winners", "hidden_losers", "mythbusters", "top_winners", "top_losers"):
        for item in out.get(bucket_key) or []:
            _loc_entry(item)

    out["map_label"] = MAP_LABELS_I18N.get(bkey, MAP_LABELS_I18N["en"]).get(
        str(out.get("game_map") or "sr"), out.get("map_label")
    )
    out["target_label"] = localize_target_label(out.get("target_profile"), riot_locale)

    sc = out.get("share_card")
    if isinstance(sc, dict):
        to_disp = str(out.get("to_display_version") or out.get("to_version") or "")
        from_disp = str(out.get("from_display_version") or out.get("from_version") or "")
        count = int(out.get("champions_scanned") or 0)
        sc["headline"] = share_bundle["headline"].format(patch=to_disp)
        sc["subtitle"] = share_bundle["subtitle"].format(
            patch=to_disp, from_patch=from_disp, count=count
        )
        _loc_entry(sc.get("top_winner"))
        _loc_entry(sc.get("top_hidden_mover"))
        _loc_entry(sc.get("top_myth"))

    return out


PVE_LAB_I18N: Dict[str, Dict[str, Any]] = {
    "tr": {
        "monsters": {"dragon": "Elemental Ejderha", "turret_overgrowth": "Kule Plakası (Kristal Büyüme)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Çok Hızlı", "MODERATE": "Orta Hız", "SLOW": "Yavaş"},
        "stats": {"ap": "Yetenek Gücü (AP)", "bonus_ad": "İlave AD", "total_ad": "Toplam AD"},
    },
    "en": {
        "monsters": {"dragon": "Elemental Dragon", "turret_overgrowth": "Turret Plates (Crystalline Overgrowth)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Fast", "MODERATE": "Moderate", "SLOW": "Slow"},
        "stats": {"ap": "AP", "bonus_ad": "Bonus AD", "total_ad": "Total AD"},
    },
    "de": {
        "monsters": {"dragon": "Elementardrache", "turret_overgrowth": "Turmplatten (Kristalliner Bewuchs)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Schnell", "MODERATE": "Mittel", "SLOW": "Langsam"},
        "stats": {"ap": "Fähigkeitsstärke (AP)", "bonus_ad": "Bonus-AD", "total_ad": "Gesamt-AD"},
    },
    "es": {
        "monsters": {"dragon": "Dragón Elemental", "turret_overgrowth": "Placas de Torreta (Sobrecrecimiento)", "baron": "Barón Nashor"},
        "tiers": {"FAST": "Rápido", "MODERATE": "Moderado", "SLOW": "Lento"},
        "stats": {"ap": "Poder de Habilidad (AP)", "bonus_ad": "AD Adicional", "total_ad": "AD Total"},
    },
    "fr": {
        "monsters": {"dragon": "Dragon élémentaire", "turret_overgrowth": "Plaques de tourelle (Excroissance)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Rapide", "MODERATE": "Modéré", "SLOW": "Lent"},
        "stats": {"ap": "Puissance (AP)", "bonus_ad": "AD bonus", "total_ad": "AD total"},
    },
    "it": {
        "monsters": {"dragon": "Drago Elementale", "turret_overgrowth": "Corazze Torre (Escrescenza Cristallina)", "baron": "Barone Nashor"},
        "tiers": {"FAST": "Veloce", "MODERATE": "Moderato", "SLOW": "Lento"},
        "stats": {"ap": "Potere Magico (AP)", "bonus_ad": "AD Bonus", "total_ad": "AD Totale"},
    },
    "pt": {
        "monsters": {"dragon": "Dragão Elemental", "turret_overgrowth": "Barricadas da Torre (Supercrescimento)", "baron": "Barão Na'Shor"},
        "tiers": {"FAST": "Rápido", "MODERATE": "Moderado", "SLOW": "Lento"},
        "stats": {"ap": "Poder de Habilidade (AP)", "bonus_ad": "AD Bônus", "total_ad": "AD Total"},
    },
    "pl": {
        "monsters": {"dragon": "Smok Żywiołów", "turret_overgrowth": "Opancerzenie Wieży (Przerost)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Szybko", "MODERATE": "Średnio", "SLOW": "Wolno"},
        "stats": {"ap": "Moc Umiejętności (AP)", "bonus_ad": "Dodatkowe AD", "total_ad": "Całkowite AD"},
    },
    "ru": {
        "monsters": {"dragon": "Стихийный дракон", "turret_overgrowth": "Пластины башни (Кристальный рост)", "baron": "Барон Нашор"},
        "tiers": {"FAST": "Быстро", "MODERATE": "Средне", "SLOW": "Медленно"},
        "stats": {"ap": "Сила умений (AP)", "bonus_ad": "Доп. AD", "total_ad": "Общая AD"},
    },
    "cs": {
        "monsters": {"dragon": "Živelný drak", "turret_overgrowth": "Pláty věže (Krystalický přerůst)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Rychle", "MODERATE": "Středně", "SLOW": "Pomalu"},
        "stats": {"ap": "Síla schopností (AP)", "bonus_ad": "Bonusové AD", "total_ad": "Celkové AD"},
    },
    "el": {
        "monsters": {"dragon": "Στοιχειακός Δράκος", "turret_overgrowth": "Πλάκες Πύργου (Κρυσταλλική Ανάπτυξη)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Γρήγορα", "MODERATE": "Μέτρια", "SLOW": "Αργά"},
        "stats": {"ap": "AP", "bonus_ad": "Μπόνους AD", "total_ad": "Συνολικό AD"},
    },
    "hu": {
        "monsters": {"dragon": "Elemi Sárkány", "turret_overgrowth": "Toronypáncél (Kristálynövekedés)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Gyors", "MODERATE": "Közepes", "SLOW": "Lassú"},
        "stats": {"ap": "Varázserő (AP)", "bonus_ad": "Bónusz AD", "total_ad": "Teljes AD"},
    },
    "ro": {
        "monsters": {"dragon": "Dragon Elemental", "turret_overgrowth": "Armură Turn (Creștere Cristalină)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Rapid", "MODERATE": "Moderat", "SLOW": "Lent"},
        "stats": {"ap": "AP", "bonus_ad": "AD Bonus", "total_ad": "AD Total"},
    },
    "ar": {
        "monsters": {"dragon": "تنين العناصر", "turret_overgrowth": "دروع البرج (النمو البلوري)", "baron": "بارون ناشور"},
        "tiers": {"FAST": "سريع", "MODERATE": "متوسط", "SLOW": "بطيء"},
        "stats": {"ap": "قوة القدرة (AP)", "bonus_ad": "AD إضافي", "total_ad": "إجمالي AD"},
    },
    "ja": {
        "monsters": {"dragon": "エレメンタルドレイク", "turret_overgrowth": "タワープレート (結晶成長)", "baron": "バロンナッシャー"},
        "tiers": {"FAST": "高速", "MODERATE": "標準", "SLOW": "低速"},
        "stats": {"ap": "魔力 (AP)", "bonus_ad": "増加AD", "total_ad": "合計AD"},
    },
    "ko": {
        "monsters": {"dragon": "원소 드래곤", "turret_overgrowth": "포탑 방패 (수정 과성장)", "baron": "내셔 남작"},
        "tiers": {"FAST": "매우 빠름", "MODERATE": "보통", "SLOW": "느림"},
        "stats": {"ap": "주문력 (AP)", "bonus_ad": "추가 공격력", "total_ad": "총 공격력"},
    },
    "zh-TW": {
        "monsters": {"dragon": "元素飛龍", "turret_overgrowth": "防禦塔鍍層 (晶體增生)", "baron": "巴龍納什"},
        "tiers": {"FAST": "快速", "MODERATE": "中等", "SLOW": "緩慢"},
        "stats": {"ap": "魔法攻擊 (AP)", "bonus_ad": "額外物攻", "total_ad": "總物攻"},
    },
    "th": {
        "monsters": {"dragon": "มังกรธาตุ", "turret_overgrowth": "เกราะป้อมปราการ (Crystalline Overgrowth)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "เร็วมาก", "MODERATE": "ปานกลาง", "SLOW": "ช้า"},
        "stats": {"ap": "พลังเวท (AP)", "bonus_ad": "โบนัส AD", "total_ad": "AD รวม"},
    },
    "vi": {
        "monsters": {"dragon": "Rồng Nguyên Tố", "turret_overgrowth": "Lớp Giáp Trụ (Quá Tải Tinh Thể)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Nhanh", "MODERATE": "Trung bình", "SLOW": "Chậm"},
        "stats": {"ap": "Sức mạnh phép thuật (AP)", "bonus_ad": "SMCK Cộng thêm", "total_ad": "Tổng SMCK"},
    },
    "id": {
        "monsters": {"dragon": "Elemental Dragon", "turret_overgrowth": "Turret Plates (Crystalline Overgrowth)", "baron": "Baron Nashor"},
        "tiers": {"FAST": "Cepat", "MODERATE": "Sedang", "SLOW": "Lambat"},
        "stats": {"ap": "AP", "bonus_ad": "Bonus AD", "total_ad": "Total AD"},
    },
}


def localize_pve_lab_report(
    report: Dict[str, Any],
    lang: Optional[str],
    version: Optional[str] = None,
) -> Dict[str, Any]:
    """Localizes PvE Waveclear, Epic Monster Benchmarks, ARAM context, and items across all 25 LoL locales."""
    riot_locale, bkey, _ = normalize_locale(lang)
    out = copy.deepcopy(report)
    out["game_context"] = localize_game_context(out.get("game_context"), riot_locale)

    loc = get_ddragon_localization(version, riot_locale) or {}
    champs_map = loc.get("champions") or {}
    items_map = loc.get("items") or {}

    ckey = out.get("champion_key")
    if ckey and ckey in champs_map:
        out["champion_name"] = champs_map[ckey].get("name", out.get("champion_name"))

    for it in out.get("items") or []:
        iid = str(it.get("item_id") or "")
        if iid in items_map:
            it["name"] = items_map[iid]

    bundle = PVE_LAB_I18N.get(bkey, PVE_LAB_I18N["en"])
    stats_map = bundle["stats"]
    monsters_map = bundle["monsters"]
    tiers_map = bundle["tiers"]

    for row in out.get("waveclear_breakpoints") or []:
        s_key = str(row.get("scaling_stat") or "")
        row["scaling_stat_label"] = stats_map.get(s_key, s_key.upper() if s_key else "-")

    for mon in out.get("objective_benchmarks") or []:
        mkey = str(mon.get("monster_key") or "")
        if mkey in monsters_map:
            mon["monster_name"] = monsters_map[mkey]
        tkey = str(mon.get("speed_tier") or "")
        if tkey in tiers_map:
            mon["speed_label"] = tiers_map[tkey]

    return out


PIVOT_AND_TRAP_I18N: Dict[str, Dict[str, Any]] = {
    "tr": {
        "states": {
            "behind": "Gerideyim (Comeback / Tempo)",
            "even": "Başabaş (Dengeli Standart)",
            "ahead": "Öndeyim (Kartopu / Taşıyıcı)",
        },
        "rules": {
            "behind": "Riskli yük eşyalarını ve 3500g+ pahalı duvarları atla; uygun maliyetli %Delme, Yetenek Hızı ve hayatta kalma eşyalarıyla erken güçlen.",
            "even": "Çekirdek eşya patlamaları, delme ve dengeli savunma arasında standart güç eğrisini izle.",
            "ahead": "Rakipler ölçeklenmeden oyunu bitirmek için çarpan eşyalar, sabit delme ve yüksek kartopu tavanıyla liderliği büyüt.",
        },
        "risk": {"HIGH": "YÜKSEK RİSK", "MODERATE": "ORTA RİSK"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": (
                "Kartopu / Hayatta Kalma Yanlılığı Tuzağı",
                "İstatistik sitelerinde kazanma oranı yüksek görünür çünkü genelde zaten kazanılan maçlarda alınır; gerideyken ölürsen altın boşa gider.",
            ),
            "LUXURY_GOLD_WALL_TRAP": (
                "Pahalı Lüks Eşya Duvarı Tuzağı",
                "Savunma vermeyen 3400g+ eşyalar, altın gerisindeyken 2. ve 3. eşya güç patlamanı dakikalarca geciktirir.",
            ),
            "FLAT_PEN_EXECUTION_TRAP": (
                "Sabit Delme / Bitiricilik Tuzağı",
                "Rakipler zırh/büyü direnci çıktığında veya kombo atamadan eridiğinde sabit delmenin değeri hızla düşer.",
            ),
        },
    },
    "en": {
        "states": {"behind": "Behind (Comeback / Tempo)", "even": "Even (Balanced Standard)", "ahead": "Ahead (Snowball / Carry)"},
        "rules": {
            "behind": "Skip risky stacking or 3500g+ luxury walls; spike earlier with affordable %Penetration, Ability Haste, and survival anchors.",
            "even": "Follow standard power-curve efficiency mixing core spikes, penetration, and balanced defense.",
            "ahead": "Accelerate your lead with multiplier capstones, flat penetration, and high-ceiling snowball items.",
        },
        "risk": {"HIGH": "HIGH RISK", "MODERATE": "MODERATE RISK"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": (
                "Win-More Stacking Trap",
                "Inflates win-rate on stat sites due to survivorship bias; dying from behind destroys stack gold value.",
            ),
            "LUXURY_GOLD_WALL_TRAP": (
                "Luxury Gold-Wall Trap",
                "Zero-defense 3400g+ items stall your 2nd/3rd item power spike when behind on income.",
            ),
            "FLAT_PEN_EXECUTION_TRAP": (
                "Flat-Pen Bias Trap",
                "Flat penetration drops off sharply once targets build resistances or threaten burst first.",
            ),
        },
    },
    "de": {
        "states": {"behind": "Zurückliegend (Comeback)", "even": "Ausgeglichen (Standard)", "ahead": "Vorne (Snowball)"},
        "rules": {
            "behind": "Teure 3500g-Items meiden; günstiger mit %Durchdringung, Eile und Überleben skalieren.",
            "even": "Standard-Power-Curve aus Kern-Spikes und ausgewogener Verteidigung.",
            "ahead": "Vorsprung mit Multiplikator-Items und Snowball-Spitzen ausbauen.",
        },
        "risk": {"HIGH": "HOHES RISIKO", "MODERATE": "MITTLERES RISIKO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Snowball-Stacking-Falle", "Hohe Winrate nur durch Führung; verliert Wert bei Rückstand."),
            "LUXURY_GOLD_WALL_TRAP": ("Luxus-Goldmauer-Falle", "Sehr teure Items ohne Abwehr verzögern deinen Spike."),
            "FLAT_PEN_EXECUTION_TRAP": ("Flat-Pen-Falle", "Verliert gegen frühe Resistenzen stark an Wirkung."),
        },
    },
    "es": {
        "states": {"behind": "Por Detrás (Remontada)", "even": "Igualado (Estándar)", "ahead": "Por Delante (Snowball)"},
        "rules": {
            "behind": "Evita muros de 3500g+; prioriza penetración porcentual barata, aceleración y supervivencia.",
            "even": "Curva de poder equilibrada entre daño base, penetración y defensa.",
            "ahead": "Acelera la ventaja con multiplicadores altos y objetos de snowball.",
        },
        "risk": {"HIGH": "ALTO RIESGO", "MODERATE": "RIESGO MODERADO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Trampa de Cargas Win-More", "Tasa de victoria inflada por ventaja previa; arriesgada al ir detrás."),
            "LUXURY_GOLD_WALL_TRAP": ("Trampa de Muro de Oro", "Objetos muy caros sin defensa retrasan tu pico de poder."),
            "FLAT_PEN_EXECUTION_TRAP": ("Trampa de Penetración Plana", "Pierde valor si el rival arma armadura/resistencia mágica."),
        },
    },
    "fr": {
        "states": {"behind": "En Retard (Comeback)", "even": "Équilibré (Standard)", "ahead": "En Avance (Snowball)"},
        "rules": {
            "behind": "Évitez les objets à 3500g+ sans défense; accélérez votre pic avec pénétration % et survie.",
            "even": "Courbe de puissance équilibrée entre pics principaux et défense.",
            "ahead": "Creusez l'écart avec des multiplicateurs et objets de snowball.",
        },
        "risk": {"HIGH": "RISQUE ÉLEVÉ", "MODERATE": "RISQUE MODÉRÉ"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Piège à Stacks Win-More", "Taux de victoire gonflé par biais de survie; risqué en retard."),
            "LUXURY_GOLD_WALL_TRAP": ("Piège Coût Élevé", "Un objet très cher sans défense retarde votre pic d'objets."),
            "FLAT_PEN_EXECUTION_TRAP": ("Piège Pénétration Fixe", "Efficacité réduite dès que l'ennemi achète des résistances."),
        },
    },
    "it": {
        "states": {"behind": "In Svantaggio (Comeback)", "even": "In Pari (Standard)", "ahead": "In Vantaggio (Snowball)"},
        "rules": {
            "behind": "Evita muri da 3500g+; anticipa il picco con penetrazione %, velocità abilità e difesa.",
            "even": "Curva di potenza bilanciata tra picchi chiave e difese.",
            "ahead": "Massimizza il vantaggio con moltiplicatori e oggetti da snowball.",
        },
        "risk": {"HIGH": "ALTO RISCHIO", "MODERATE": "RISCHIO MEDIO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Trappola da Snowball", "Win-rate gonfiato da partite già vinte; rischioso in svantaggio."),
            "LUXURY_GOLD_WALL_TRAP": ("Trappola Oro Elevato", "Oggetti costosi senza difese ritardano il power spike."),
            "FLAT_PEN_EXECUTION_TRAP": ("Trappola Penetrazione Fissa", "Cala contro nemici con resistenze o forte burst."),
        },
    },
    "pt": {
        "states": {"behind": "Atrás (Virada / Tempo)", "even": "Equilibrado (Padrão)", "ahead": "Na Frente (Snowball)"},
        "rules": {
            "behind": "Evite itens caros de 3500g+; antecipe seu pico com penetração %, aceleração e defesa.",
            "even": "Curva padrão equilibrando picos principais, penetração e defesa.",
            "ahead": "Amplie a vantagem com multiplicadores e itens de snowball.",
        },
        "risk": {"HIGH": "ALTO RISCO", "MODERATE": "RISCO MODERADO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Armadilha de Acúmulos", "Taxa de vitória inflada ao já estar na frente; arriscado atrás."),
            "LUXURY_GOLD_WALL_TRAP": ("Armadilha de Custo Alto", "Itens caros sem defesa atrasam seu pico no meio de jogo."),
            "FLAT_PEN_EXECUTION_TRAP": ("Armadilha de Penetração Fixa", "Perde eficiência contra resistências ou ameaças de burst."),
        },
    },
    "pl": {
        "states": {"behind": "W Tyle (Comeback)", "even": "Równo (Standard)", "ahead": "Na Prowadzeniu (Snowball)"},
        "rules": {
            "behind": "Omiń drogie przedmioty 3500g+; wybierz tańszą penetrację % i przeżywalność.",
            "even": "Zrównoważona krzywa mocy łącząca rdzeń i obronę.",
            "ahead": "Przyspiesz przewagę mnożnikami obrażeń i śnieżną kulą.",
        },
        "risk": {"HIGH": "WYSOKIE RYZYKO", "MODERATE": "ŚREDNIE RYZYKO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Pułapka Snowballa", "Zawyżony winrate z wygranych gier; ryzykowna w tyle."),
            "LUXURY_GOLD_WALL_TRAP": ("Pułapka Drogiego Zakupu", "Kosztowny przedmiot bez obrony opóźnia skok mocy."),
            "FLAT_PEN_EXECUTION_TRAP": ("Pułapka Płaskiej Penetracji", "Traci moc przeciwko odpornościom wroga."),
        },
    },
    "ru": {
        "states": {"behind": "Отставание (Камбэк)", "even": "Равная игра (Стандарт)", "ahead": "Преимущество (Сноуболл)"},
        "rules": {
            "behind": "Избегайте дорогих предметов 3500g+; берите доступное %пробивание, ускорение и защиту.",
            "even": "Сбалансированная кривая силы между уроном и защитой.",
            "ahead": "Ускоряйте победу множителями урона и сноуболл-предметами.",
        },
        "risk": {"HIGH": "ВЫСОКИЙ РИСК", "MODERATE": "СРЕДНИЙ РИСК"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Ловушка стаков сноуболла", "Винрейт завышен из-за покупки при победе; невыгодно при отставании."),
            "LUXURY_GOLD_WALL_TRAP": ("Ловушка дорогого предмета", "Дорогие предметы без защиты задерживают ваш силовой пик."),
            "FLAT_PEN_EXECUTION_TRAP": ("Ловушка плоского пробивания", "Теряет ценность при появлении брони и сопротивления у врага."),
        },
    },
    "cs": {
        "states": {"behind": "Pozadu (Comeback)", "even": "Vyrovnaně (Standard)", "ahead": "Napřed (Snowball)"},
        "rules": {
            "behind": "Vyhni se drahým předmětům 3500g+; zvol levnější %průraznost a obranu.",
            "even": "Vyvážená křivka síly se standardními jádry.",
            "ahead": "Navyš náskok násobiteli poškození a snowball předměty.",
        },
        "risk": {"HIGH": "VYSOKÉ RIZIKO", "MODERATE": "STŘEDNÍ RIZIKO"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Past Snowball Stacků", "Zkreslený winrate z vyhraných her; riskantní pozadu."),
            "LUXURY_GOLD_WALL_TRAP": ("Past Drahého Předmětu", "Drahý předmět bez obrany zdržuje power spike."),
            "FLAT_PEN_EXECUTION_TRAP": ("Past Ploché Průraznosti", "Ztrácí sílu proti nepřátelským rezistencím."),
        },
    },
    "el": {
        "states": {"behind": "Πίσω (Comeback)", "even": "Ισορροπημένα (Πρότυπο)", "ahead": "Μπροστά (Snowball)"},
        "rules": {
            "behind": "Αποφύγετε ακριβά αντικείμενα 3500g+· προτιμήστε οικονομική διάτρηση % και επιβίωση.",
            "even": "Τυπική ισορροπημένη καμπύλη ισχύος.",
            "ahead": "Ενισχύστε το προβάδισμα με πολλαπλασιαστές ζημιάς.",
        },
        "risk": {"HIGH": "ΥΨΗΛΟ ΡΙΣΚΟ", "MODERATE": "ΜΕΤΡΙΟ ΡΙΣΚΟ"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Παγίδα Win-Rate Στοίβαξης", "Υψηλό winrate μόνο όταν είστε ήδη μπροστά."),
            "LUXURY_GOLD_WALL_TRAP": ("Παγίδα Υψηλού Κόστους", "Ακριβά αντικείμενα χωρίς άμυνα καθυστερούν το spike."),
            "FLAT_PEN_EXECUTION_TRAP": ("Παγίδα Σταθερής Διάτρησης", "Χάνει αξία απέναντι σε αντιστάσεις."),
        },
    },
    "hu": {
        "states": {"behind": "Hátrányban (Comeback)", "even": "Kiegyenlített (Alap)", "ahead": "Előnyben (Snowball)"},
        "rules": {
            "behind": "Kerüld a 3500g+ luxus tárgyakat; válassz olcsóbb %átütést és túlélést.",
            "even": "Kiegyensúlyozott erőgörbe a fő tárgyakkal.",
            "ahead": "Építsd tovább az előnyt sebzésszorzó tárgyakkal.",
        },
        "risk": {"HIGH": "MAGAS KOCKÁZAT", "MODERATE": "KÖZEPES KOCKÁZAT"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Snowball Csapda", "A statisztika torzít, mert előnyben veszik meg."),
            "LUXURY_GOLD_WALL_TRAP": ("Drága Aranyfal Csapda", "Védelem nélküli drága tárgy késlelteti az erőcsúcsot."),
            "FLAT_PEN_EXECUTION_TRAP": ("Fix Átütés Csapda", "Ellenállás ellen gyorsan veszít értékéből."),
        },
    },
    "ro": {
        "states": {"behind": "În Urmă (Comeback)", "even": "Echilibrat (Standard)", "ahead": "În Față (Snowball)"},
        "rules": {
            "behind": "Evită obiectele de 3500g+; alege penetrare % accesibilă și supraviețuire.",
            "even": "Curbă standard de putere și apărare echilibrată.",
            "ahead": "Amplifică avantajul cu multiplicatori și snowball.",
        },
        "risk": {"HIGH": "RISC RIDICAT", "MODERATE": "RISC MODERAT"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Capcană Win-More", "Win-rate umflat din meciuri deja câștigate."),
            "LUXURY_GOLD_WALL_TRAP": ("Capcană Cost Ridicat", "Obiectele scumpe fără apărare întârzie vârful de putere."),
            "FLAT_PEN_EXECUTION_TRAP": ("Capcană Penetrare Fixă", "Scade în eficiență contra rezistențelor."),
        },
    },
    "ar": {
        "states": {"behind": "متأخر (عودة / إيقاع)", "even": "متكافئ (قياسي)", "ahead": "متقدم (توسيع الفارق)"},
        "rules": {
            "behind": "تجنب عناصر 3500+ ذهب المكلفة؛ اعتمد الاختراق النسبي والبقاء على قيد الحياة.",
            "even": "مسار قوة متوازن بين الضرر والدفاع.",
            "ahead": "وسّع تفوقك بمضاعفات الضرر وعناصر السيطرة.",
        },
        "risk": {"HIGH": "مخاطرة عالية", "MODERATE": "مخاطرة متوسطة"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("فخ التراكم التضليلي", "نسبة الفوز مرتفعة لأنها تُشترى عند التقدم غالباً."),
            "LUXURY_GOLD_WALL_TRAP": ("فخ التكلفة الباهظة", "العناصر الباهظة بلا دفاع تؤخر ذروة قوتك."),
            "FLAT_PEN_EXECUTION_TRAP": ("فخ الاختراق الثابت", "يفقد فعاليته أمام دروع ومقاومة السحر."),
        },
    },
    "ja": {
        "states": {"behind": "劣勢 (立て直し / テンポ)", "even": "互角 (標準バランス)", "ahead": "優勢 (スノーボール)"},
        "rules": {
            "behind": "3500G以上の高額装備を避け、低コストの%貫通・スキルヘイスト・防御を優先。",
            "even": "コア火力と耐久をバランス良く伸ばす標準ルート。",
            "ahead": "倍率装備と固定貫通でリードを一気に押し切る構成。",
        },
        "risk": {"HIGH": "高リスク", "MODERATE": "中リスク"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("勝率バイアス罠 (スタック)", "有利時にのみ買われやすく勝率が過大表示されがちです。"),
            "LUXURY_GOLD_WALL_TRAP": ("高額ゴールドの壁罠", "耐久なしの3400G+装備は不利時のパワースパイクを大きく遅らせます。"),
            "FLAT_PEN_EXECUTION_TRAP": ("固定貫通偏重の罠", "敵が防御を積むと急激に価値が落ちます。"),
        },
    },
    "ko": {
        "states": {"behind": "불리함 (역전 / 템포)", "even": "반반 (표준 밸런스)", "ahead": "유리함 (스노우볼)"},
        "rules": {
            "behind": "3500G 이상 고가 코어 대신 가성비 %관통·스킬 가속·생존 코어로 타이밍을 당기세요.",
            "even": "핵심 코어와 관통, 밸런스 방어를 조화시킨 표준 빌드.",
            "ahead": "증폭 코어와 고정 관통으로 스노우볼을 굴려 게임을 빠르게 끝내세요.",
        },
        "risk": {"HIGH": "고위험 함정", "MODERATE": "주의 필요"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("승률 착시 스택 함정", "이미 이긴 게임에서만 구매해 통계 승률이 부풀려진 아이템입니다."),
            "LUXURY_GOLD_WALL_TRAP": ("고가 코어 골드 장벽", "방어 스탯 없는 3400G+ 코어는 불리할 때 2~3코어 타이밍을 늦춥니다."),
            "FLAT_PEN_EXECUTION_TRAP": ("고정 관통 편중 함정", "적이 방어/마저를 올리면 효율이 급감합니다."),
        },
    },
    "zh-TW": {
        "states": {"behind": "逆風 (止損 / 節奏)", "even": "均勢 (標準平衡)", "ahead": "順風 (滾雪球)"},
        "rules": {
            "behind": "避開 3500G+ 高價裝，優先便宜的百分比穿透、技能疾速與保命裝。",
            "even": "兼顧核心爆發與防禦的標準出裝節奏。",
            "ahead": "以增幅裝與固定穿透擴大領先快速結束遊戲。",
        },
        "risk": {"HIGH": "高風險陷阱", "MODERATE": "中度風險"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("勝率倖存者偏差陷阱", "多半在順風才購買導致數據虛高，逆風陣亡極虧。"),
            "LUXURY_GOLD_WALL_TRAP": ("高價豪華裝門檻陷阱", "無防禦的高價大裝會拖延逆風時期的強勢期。"),
            "FLAT_PEN_EXECUTION_TRAP": ("固定穿透陷阱", "敵方撐起雙防後收益大幅下降。"),
        },
    },
    "th": {
        "states": {"behind": "เสียเปรียบ (คัมแบ็ก)", "even": "สูสี (มาตรฐาน)", "ahead": "ได้เปรียบ (สโนว์บอล)"},
        "rules": {
            "behind": "เลี่ยงไอเทมแพง 3500g+ เน้นเจาะเกราะ % ราคาคุ้มค่าและไอเทมเอาตัวรอด",
            "even": "สมดุลระหว่างดาเมจหลักและการป้องกัน",
            "ahead": "เร่งความได้เปรียบด้วยไอเทมตัวคูณและสโนว์บอล",
        },
        "risk": {"HIGH": "เสี่ยงสูง", "MODERATE": "เสี่ยงปานกลาง"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("กับดัก Win-Rate สะสมแต้ม", "Win-rate สูงเพราะมักซื้อตอนนำอยู่แล้ว"),
            "LUXURY_GOLD_WALL_TRAP": ("กับดักไอเทมราคาแพง", "ไอเทมแพงที่ไร้การป้องกันทำให้ power spike ช้าลง"),
            "FLAT_PEN_EXECUTION_TRAP": ("กับดักเจาะเกราะคงที่", "ลดประสิทธิภาพเมื่อศัตรูออกเกราะ/ต้านทานเวท"),
        },
    },
    "vi": {
        "states": {"behind": "Thua Thiệt (Lật Kèo)", "even": "Cân Bằng (Chuẩn)", "ahead": "Dẫn Trước (Lăn Cầu Tuyết)"},
        "rules": {
            "behind": "Tránh trang bị đắt 3500g+; ưu tiên xuyên % giá rẻ, hồi kỹ năng và sinh tồn.",
            "even": "Cân bằng chuẩn giữa sát thương lõi và phòng thủ.",
            "ahead": "Tận dụng trang bị khuếch đại và xuyên giáp/kháng phép phẳng để kết thúc sớm.",
        },
        "risk": {"HIGH": "RỦI RO CAO", "MODERATE": "RỦI RO VỪA"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Bẫy Tích Số Win-More", "Tỷ lệ thắng bị thổi phồng do chỉ lên khi đang thắng."),
            "LUXURY_GOLD_WALL_TRAP": ("Bẫy Trang Bị Quá Đắt", "Trang bị đắt thiếu phòng thủ làm chậm ngưỡng sức mạnh khi thua tiền."),
            "FLAT_PEN_EXECUTION_TRAP": ("Bẫy Xuyên Cố Định", "Giảm hiệu quả mạnh khi đối thủ lên kháng phép hoặc giáp."),
        },
    },
    "id": {
        "states": {"behind": "Tertinggal (Comeback)", "even": "Seimbang (Standar)", "ahead": "Unggul (Snowball)"},
        "rules": {
            "behind": "Hindari item mahal 3500g+; pilih penetrasi % terjangkau dan item bertahan.",
            "even": "Kurva kekuatan standar antara damage inti dan pertahanan.",
            "ahead": "Percepat keunggulan dengan item pengganda dan snowball.",
        },
        "risk": {"HIGH": "RISIKO TINGGI", "MODERATE": "RISIKO SEDANG"},
        "traps": {
            "STACKING_SNOWBALL_TRAP": ("Jebakan Stack Win-More", "Win-rate terlihat tinggi karena biasanya dibeli saat sudah menang."),
            "LUXURY_GOLD_WALL_TRAP": ("Jebakan Item Mahal", "Item mahal tanpa pertahanan menunda power spike saat tertinggal."),
            "FLAT_PEN_EXECUTION_TRAP": ("Jebakan Flat Pen", "Efektivitas turun tajam saat musuh membeli armor atau MR."),
        },
    },
}


def _localize_pivot_and_traps(
    out: Dict[str, Any],
    bkey: str,
    items_map: Dict[str, str],
) -> None:
    """Translates winrate_trap_warnings and 3-way Ahead/Even/Behind pivot tree entries."""
    bundle = PIVOT_AND_TRAP_I18N.get(bkey, PIVOT_AND_TRAP_I18N["en"])
    states_map = bundle["states"]
    rules_map = bundle["rules"]
    risk_map = bundle["risk"]
    traps_map = bundle["traps"]

    for warn in out.get("winrate_trap_warnings") or []:
        iid = str(warn.get("item_id") or "")
        if iid in items_map:
            warn["item_name"] = items_map[iid]
        tcode = str(warn.get("trap_code") or "")
        if tcode in traps_map:
            warn["trap_title"], warn["trap_reason"] = traps_map[tcode]
        rlevel = str(warn.get("risk_level") or "")
        if rlevel in risk_map:
            warn["risk_label"] = risk_map[rlevel]
        alt = warn.get("comeback_alternative")
        if isinstance(alt, dict):
            aid = str(alt.get("item_id") or "")
            if aid in items_map:
                alt["name"] = items_map[aid]

    pt = out.get("pivot_tree")
    if isinstance(pt, dict):
        active = str(pt.get("active_game_state") or "even")
        pt["active_state_label"] = states_map.get(active, pt.get("active_state_label"))
        pt["strategy_summary"] = rules_map.get(active, pt.get("strategy_summary"))
        pivots = pt.get("pivots")
        if isinstance(pivots, dict):
            for skey, node in pivots.items():
                if not isinstance(node, dict):
                    continue
                node["state_label"] = states_map.get(skey, node.get("state_label"))
                node["tactical_rule"] = rules_map.get(skey, node.get("tactical_rule"))
                for it in node.get("items") or []:
                    iid = str(it.get("item_id") or "")
                    if iid in items_map:
                        it["name"] = items_map[iid]
                for sw in node.get("swapped_in_items") or []:
                    iid = str(sw.get("item_id") or "")
                    if iid in items_map:
                        sw["name"] = items_map[iid]


TR_COMPONENT_NAMES: Dict[str, str] = {
    "1055": "Doran'ın Kılıcı",
    "1054": "Doran'ın Kalkanı",
    "1056": "Doran'ın Yüzüğü",
    "3865": "Dünya Atlası",
    "1101": "Közpençe Yavrusu",
    "1102": "Yelgezer Yavrusu",
    "1103": "Yosunboğan Fidanı",
    "2051": "Muhafız Boynuzu",
    "3112": "Muhafız Küresi",
    "3184": "Muhafız Çekici",
    "3802": "Kayıp Cilt",
    "2508": "Kader Külleri",
    "3077": "Tiamat",
    "3134": "Dişli Kama",
    "3057": "Pırıltı",
    "1038": "A.M.K. Kılıcı",
    "6670": "Öğlen Okçusu",
    "3067": "Alevcevher",
    "3108": "Şeytani Külliyat",
    "3916": "Unutulmuş Küre",
    "3123": "Celladın Çağrısı",
    "3076": "Çivili Yelek",
    "3082": "Nöbetçi Zırhı",
    "2420": "Arayıcının Kolçakları",
    "1029": "Dokuma Zırh",
    "1033": "Büyübozan Pelerin",
}

COACH_BLUEPRINT_I18N: Dict[str, Dict[str, Any]] = {
    "tr": {
        "phases": {
            "lane_start": "Koridor Başlangıcı & Hayatta Kalma",
            "first_recall": "İlk Dönüş Bileşeni & Bekletilecek Eşya",
            "two_item_core": "2-Eşya Çekirdek Patlama & Çizme",
            "late_breakpoints": "3.+ Slot Kırılma Noktası & Ödül Kuralı",
        },
        "verdicts": {
            "SAFE": "GÜVENLİ MARJ",
            "CAUTION": "DİKKATLİ TAKAS",
            "LETHAL_RISK": "TEK KOMBO RİSKİ",
        },
        "bp_mr": "Rakipler +{val} ekstra Büyü Direnci (Merkür veya Büyübozan Pelerin) aldığında Hiçlik Değneği (%40), 15 Sabit Büyü Nüfuzunu matematiksel olarak geçer.",
        "bp_armor": "Hedefin toplam Zırhı {val} değerini aştığında %35 Zırh Delme (Dominik/Serylda), 18 Zırh Deşmeyi matematiksel olarak geçer.",
        "ahead_rule": "Öndeyken (Ödül Koruma): Kafandaki 1000g Ödülü vermemek için 2 çekirdek eşyanın yanına 3. slotta bir savunma çapası (Zhonya/Ölümün Dansı/Maw) ekle.",
        "behind_rule": "Gerideyken (Geri Dönüş): 3500g+ lüks duvarları atla; rakip ödüllerini alabilmek için ucuz %Delme ve hasar patlamasına yönel.",
        "core_rule": "Reaktif lüks eşyalara sapmadan önce 2 proaktif çekirdek eşyanı + Çizmeni tamamla (Çekirdek maliyet: {gold}g).",
        "sit_on_rule": "İlk dönüşte {recall} ({rg}g) için minyon dalgasını kuleye it. {sit} ({sg}g) alıp TAMAMLAMADAN ÜZERİNDE OTUR (~1900g tasarruf sağla)!",
        "recall_only_rule": "İlk dönüşte {recall} ({rg}g) alabilmek için topçu dalgasını kuleye it; harcanmamış altınla üste dönme.",
        "lane_default": "Koridor temposunu kurmak için {starter} ile başla ve {skill} sırasıyla yetenek geliştir.",
        "survival_lethal": "{opp}, Seviye 6'da tek kombo tehdidi kuruyor ({combo} hasar / {hp} can); erken savunma bileşeni/çizmesi al.",
        "survival_caution": "{opp} Seviye 6 gücüne ({combo} hasar) karşı dalga mesafeni koru; Kemik Zırh / İksir zamanlamanı dikkatli kullan.",
        "survival_safe": "{opp} karşısında Seviye 6'da +{margin} can güvenlik marjın var; doğrudan çekirdek eşyana odaklan.",
    },
    "en": {
        "phases": {
            "lane_start": "Lane Start & Survival Setup",
            "first_recall": "First Recall Component & Sit-On Counter",
            "two_item_core": "2-Item Proactive Core & Boot Timing",
            "late_breakpoints": "Slot 3+ Breakpoints & Bounty Rules",
        },
        "verdicts": {"SAFE": "SAFE MARGIN", "CAUTION": "CAREFUL TRADES", "LETHAL_RISK": "LETHAL RISK"},
    },
    "de": {
        "phases": {
            "lane_start": "Lane-Start & Überleben",
            "first_recall": "Erster Rückruf & Komponenten-Stopp",
            "two_item_core": "2-Item-Kern & Schuhe",
            "late_breakpoints": "Slot 3+ Breakpoints & Kopfgeld",
        },
        "verdicts": {"SAFE": "SICHER", "CAUTION": "VORSICHT", "LETHAL_RISK": "ALL-IN-GEFAHR"},
    },
    "es": {
        "phases": {
            "lane_start": "Inicio de Línea y Supervivencia",
            "first_recall": "Primer Regreso y Componente",
            "two_item_core": "Núcleo de 2 Objetos y Botas",
            "late_breakpoints": "Slot 3+ Umbrales y Recompensa",
        },
        "verdicts": {"SAFE": "SEGURO", "CAUTION": "PRECAUCIÓN", "LETHAL_RISK": "RIESGO LETAL"},
    },
    "fr": {
        "phases": {
            "lane_start": "Début de Ligne & Survie",
            "first_recall": "Premier Rappel & Composant",
            "two_item_core": "Cœur à 2 Objets & Bottes",
            "late_breakpoints": "Slot 3+ Seuils & Prime",
        },
        "verdicts": {"SAFE": "SÛR", "CAUTION": "PRUDENCE", "LETHAL_RISK": "RISQUE LÉTAL"},
    },
    "it": {
        "phases": {
            "lane_start": "Inizio Corsia & Sopravvivenza",
            "first_recall": "Primo Ritorno & Componente",
            "two_item_core": "Core a 2 Oggetti & Stivali",
            "late_breakpoints": "Slot 3+ Soglie & Taglia",
        },
        "verdicts": {"SAFE": "SICURO", "CAUTION": "CAUTELA", "LETHAL_RISK": "RISCHIO LETALE"},
    },
    "pt": {
        "phases": {
            "lane_start": "Início de Rota & Sobrevivência",
            "first_recall": "Primeiro Recall & Componente",
            "two_item_core": "Núcleo de 2 Itens & Botas",
            "late_breakpoints": "Slot 3+ Limiares & Recompensa",
        },
        "verdicts": {"SAFE": "SEGURO", "CAUTION": "ATENÇÃO", "LETHAL_RISK": "RISCO LETAL"},
    },
    "pl": {
        "phases": {
            "lane_start": "Start Alei i Przeżycie",
            "first_recall": "Pierwszy Powrót i Składnik",
            "two_item_core": "Rdzeń 2 Przedmiotów i Buty",
            "late_breakpoints": "Slot 3+ Progi i Nagroda",
        },
        "verdicts": {"SAFE": "BEZPIECZNIE", "CAUTION": "OSTROŻNIE", "LETHAL_RISK": "RYZYKO ZGONU"},
    },
    "ru": {
        "phases": {
            "lane_start": "Старт линии и выживание",
            "first_recall": "Первый возврат и компонент",
            "two_item_core": "Ядро из 2 предметов и ботинки",
            "late_breakpoints": "Слот 3+ Пороги и награда",
        },
        "verdicts": {"SAFE": "БЕЗОПАСНО", "CAUTION": "ОСТОРОЖНО", "LETHAL_RISK": "РИСК СМЕРТИ"},
    },
    "cs": {
        "phases": {
            "lane_start": "Start linky a přežití",
            "first_recall": "První návrat a komponenta",
            "two_item_core": "2-item jádro a boty",
            "late_breakpoints": "Slot 3+ prahy a odměna",
        },
        "verdicts": {"SAFE": "BEZPEČNÉ", "CAUTION": "POZOR", "LETHAL_RISK": "RIZIKO ZABITÍ"},
    },
    "el": {
        "phases": {
            "lane_start": "Αρχή Λωρίδας & Επιβίωση",
            "first_recall": "Πρώτη Επιστροφή & Εξάρτημα",
            "two_item_core": "Πυρήνας 2 Αντικειμένων",
            "late_breakpoints": "Slot 3+ Όρια & Bounty",
        },
        "verdicts": {"SAFE": "ΑΣΦΑΛΕΣ", "CAUTION": "ΠΡΟΣΟΧΗ", "LETHAL_RISK": "ΚΙΝΔΥΝΟΣ"},
    },
    "hu": {
        "phases": {
            "lane_start": "Ösvénykezdés és Túlélés",
            "first_recall": "Első Hazatérés és Komponens",
            "two_item_core": "2-Tárgyas Mag és Csizma",
            "late_breakpoints": "3.+ Hely Küszöbök",
        },
        "verdicts": {"SAFE": "BIZTONSÁGOS", "CAUTION": "ÓVATOSAN", "LETHAL_RISK": "HALÁLOS KOCKÁZAT"},
    },
    "ro": {
        "phases": {
            "lane_start": "Start Culoar & Supraviețuire",
            "first_recall": "Prima Întoarcere & Componentă",
            "two_item_core": "Nucleu 2 Obiecte & Cizme",
            "late_breakpoints": "Slot 3+ Praguri & Recompensă",
        },
        "verdicts": {"SAFE": "SIGUR", "CAUTION": "ATENȚIE", "LETHAL_RISK": "RISC LETAL"},
    },
    "ar": {
        "phases": {
            "lane_start": "بداية المسار والبقاء",
            "first_recall": "العودة الأولى والمكون الوقائي",
            "two_item_core": "نواة عنصرين والحذاء",
            "late_breakpoints": "نقاط التحول وحماية المكافأة",
        },
        "verdicts": {"SAFE": "هامش آمن", "CAUTION": "تداول بحذر", "LETHAL_RISK": "خطر القتل الفوري"},
    },
    "ja": {
        "phases": {
            "lane_start": "レーン開始・生存準備",
            "first_recall": "初回リコール＆止め置き素材",
            "two_item_core": "2コア完成＆ブーツ",
            "late_breakpoints": "3枠目以降の貫通閾値",
        },
        "verdicts": {"SAFE": "安全圏", "CAUTION": "慎重に", "LETHAL_RISK": "キル圏内"},
    },
    "ko": {
        "phases": {
            "lane_start": "라인 시작 & 생존 세팅",
            "first_recall": "첫 귀환 코어 재료 & 하위템 유지",
            "two_item_core": "2코어 완성 & 장화 타이밍",
            "late_breakpoints": "3코어 이후 관통 분기점",
        },
        "verdicts": {"SAFE": "안전 구간", "CAUTION": "교전 주의", "LETHAL_RISK": "원콤 위험"},
    },
    "zh-TW": {
        "phases": {
            "lane_start": "對線開局與生存配置",
            "first_recall": "首次回補與過渡散件",
            "two_item_core": "兩件核心與鞋子節奏",
            "late_breakpoints": "第三件穿透門檻與賞金保護",
        },
        "verdicts": {"SAFE": "安全空間", "CAUTION": "謹慎換血", "LETHAL_RISK": "斬殺風險"},
    },
    "th": {
        "phases": {
            "lane_start": "เริ่มเลน & เอาตัวรอด",
            "first_recall": "กลับบ้านครั้งแรก & ชิ้นส่วนแก้ทาง",
            "two_item_core": "2 ไอเทมหลัก & รองเท้า",
            "late_breakpoints": "จุดตัดเจาะเกราะ & รักษาค่าหัว",
        },
        "verdicts": {"SAFE": "ปลอดภัย", "CAUTION": "ระวังเทรด", "LETHAL_RISK": "เสี่ยงโดนเบิร์สต์"},
    },
    "vi": {
        "phases": {
            "lane_start": "Khởi Đầu & Sinh Tồn",
            "first_recall": "Về Nhà Đầu & Mảnh Giữ Nguyên",
            "two_item_core": "Lõi 2 Trang Bị & Giày",
            "late_breakpoints": "Ngưỡng Xuyên & Bảo Vệ Tiền Thưởng",
        },
        "verdicts": {"SAFE": "AN TOÀN", "CAUTION": "CẨN TRỌNG", "LETHAL_RISK": "NGUY HIỂM"},
    },
    "id": {
        "phases": {
            "lane_start": "Awal Lane & Bertahan",
            "first_recall": "Recall Pertama & Komponen",
            "two_item_core": "Core 2 Item & Sepatu",
            "late_breakpoints": "Batas Penetrasi & Bounty",
        },
        "verdicts": {"SAFE": "AMAN", "CAUTION": "HATI-HATI", "LETHAL_RISK": "RISIKO BURST"},
    },
}

TR_COACH_TIP_REPLACEMENTS: List[Tuple[str, str]] = [
    ("After 1st core component or early vs. stun/root heavy lanes.", "1. çekirdek bileşenden sonra veya ağır sersemletme/sabitleme koridorlarına karşı erken al."),
    ("Shortens stuns, roots, and slows (has 0% effect on knockups/suppression).", "Sersemletme ve sabitlemeleri kısaltır (Havaya Savurma ve Sindirmeye %0 etkilidir)."),
    ("Do not buy Mercury's Treads solely for Knockup champs (Malphite/Yasuo/Vi).", "Sırf Havaya Savurma (Malphite/Yasuo/Vi) var diye Merkür'ün Adımları alma; etkisi sıfırdır."),
    ("Early in lane against AD assassins or auto-attack carries.", "AD suikastçılara veya düz vuruş odaklı taşıyıcılara karşı koridorda erken al."),
    ("Cuts basic attack damage directly; pair with Cloth Armor to survive Lv6 all-ins.", "Düz vuruş hasarını doğrudan kırpar; Seviye 6 all-in'de hayatta kalmak için kullan."),
    ("Do not delay boots past your 1st item against heavy roaming lanes.", "Çok gezen (roam) rakiplere karşı çizmeyi 1. eşyanın sonrasına bırakma."),
    ("Usually right after your 1st completed legendary item (or earlier for lane spacing).", "Genellikle 1. tam eşyadan hemen sonra (veya koridor mesafesi gerekiyorsa daha erken) al."),
    ("Leverage extra move speed to sync wave crashes with river rotations.", "Ek hareket hızıyla dalga itme ve nehir rotasyonlarını senkronize et."),
    ("Do not upgrade Tier-2 boots before securing your 1st waveclear/mana component.", "İlk dalga temizleme/mana bileşenini almadan 2. aşama çizmeyi bitirme."),
    ("2nd slot vs. burst assassins, or 3rd slot when ahead to protect your Shutdown Bounty.", "Suikastçılara karşı 2. slotta veya öndeyken 1000g Ödülünü korumak için 3. slotta al."),
    ("Use Stasis proactively before lethal damage or key ultimates land, not at 5% HP.", "Canın %5'e inince değil, ölümcül kombo veya ulti tam düşerken proaktif bas."),
    ("Never rush full Zhonya's 1st item on mana mages; sit on Armguard after Lost Chapter.", "Mana kullanan büyücülerde 1. eşyadan tam Zhonya bitirme; Kayıp Cilt + Kolçak ile devam et."),
    ("1st or 2nd support item against heavy AoE burst compositions.", "Rakibin yoğun alan hasarı patlamasına karşı 1. veya 2. destek eşyası olarak al."),
    ("Activate Devotion shield 0.5s before enemy AoE ultimates hit your team.", "Kalkanı takımının canı bitince değil, rakip alan hasarı ultisi düşmeden 0.5 sn önce bas."),
    ("Do not wait until carries drop below 15% HP to press Locket.", "Broş'u taşıyıcıların canı %15'in altına düşene kadar bekletme."),
    ("1st/2nd support slot when one pick CC spell (Ashe/Leona/Morgana R) threatens your carry.", "Taşıyıcını tekli yakalama büyüsü (Ashe/Leona/Morgana) tehdit ediyorsa 1./2. slotta al."),
    ("Hold Purify exclusively for the lethal stun/root on your primary win-condition carry.", "Aktifi sadece ana taşıyıcına gelen ölümcül sersemletmeyi anında silmek için sakla."),
    ("Do not waste Mikael's on minor slows or non-cleanseable knockups.", "Mikael'i basit yavaşlatmalara veya temizlenemeyen havaya savurmalara harcama."),
    ("3rd slot once enemies pass ~85 Armor or ~55 MR (where %Pen beats flat pen).", "Rakipler ~85 Zırh veya ~55 Büyü Direncini geçtiğinde 3. slotta mutlaka al."),
    ("Focus front-to-back targets cleanly; %Pen applies before your flat Lethality/Magic Pen.", "Ön saftan arkaya güvenle vur; %Delme hesabı düz nüfuzdan önce uygulanır."),
    ("Do not keep stacking flat lethality/magic pen when enemies buy defensive components.", "Rakip savunma bileşeni almışken düz zırh deşme/sabit nüfuz yığmaya devam etme."),
    ("Sit on the 800g component early and upgrade to the full item only at Slot 4–5.", "Erken oyunda 800g'lik ara bileşenin üzerinde otur; tam eşyayı ancak 4.–5. slotta bitir."),
    ("Apply Grievous Wounds right as enemy drain/heal ultimates activate.", "Ağır Yara etkisini rakip iyileşme/can çalma açtığı an aktif tut."),
    ("Never complete full Morellonomicon or Thornmail 1st/2nd; the 1900g upgrade delays your core.", "1. veya 2. sıradan asla tam Morello/Çivili Zırh bitirme; 1900g fark çekirdek eşyanı geciktirir."),
    ("1st core spike (start with Sheen 900g for short-trade lane dominance).", "1. çekirdek eşya (kısa takas üstünlüğü için ilk dönüşte 900g Pırıltı ile başla)."),
    ("Space spells ~1.5s apart and weave an auto-attack between casts for multiple Spellblade procs.", "Yetenekleri ~1.5 sn arayla kullanıp araya düz vuruş sıkıştırarak pasifi defalarca tetikle."),
    ("Do not mash Q+W+E simultaneously and lose 2 extra Spellblade procs.", "Tüm yeteneklere aynı anda basıp fazladan 2 Pırıltı vuruşunu çöpe atma."),
    ("2nd or 3rd armor slot whenever the enemy drafts 2+ critical-strike threats.", "Rakipte 2 veya daha fazla kritik vuruş tehdidi varsa 2./3. zırh slotunda al."),
    ("Pop Humility slow right after engaging or peeling crit carries.", "Aktif yavaşlatmayı çatışmaya girerken veya kritik taşıyıcıları tutarken kullan."),
    ("Do not skip Randuin's for generic armor against double-crit comps.", "Çift kritik taşıyıcıya karşı Randuin yerine sıradan zırh eşyası tercih etme."),
    ("3rd slot when ahead (protects Shutdown Bounty) or 2nd/3rd against dive burst.", "Öndeyken 3. slotta (Ödül korumak için) veya dalışçı patlamasına karşı 2./3. slotta al."),
    ("Play aggressively inside Lifeline/Stasis windows without risking a 1000g throw.", "Kalkan/Zhonya pencereni bilerek oyna; rakibe 1000g Ödül verme riskini sıfırla."),
    ("Do not greed full glass-cannon at 6/0; one death hands over your entire lead.", "6/0 öndeyken tam cam top gitme; tek hata bütün altın farkını rakibe verir."),
    ("Push waves fast on spawn to unlock clean recalls and river roams.", "Dalgaları hızlı iterek temiz üs dönüşleri ve nehir rotasyonları aç."),
    ("Do not skip mana components and get shoved under turret by roaming opponents.", "Mana bileşenini atlayıp kule altında hapsolarak rakibin gezmesine izin verme."),
    ("Forces lethal thresholds against both carries and bruised frontliners.", "Hem taşıyıcıları hem dövüşçüleri tek rotasyonda eritme eşiğini açar."),
    ("Avoid forcing 1200g+ components while far behind and starved of inventory slots.", "Çok gerideyken ve çanta doluyken 1200g+ tek parça bileşenlere kilitlenme."),
    ("Play around this completed item spike on dragon/voidgrub timers.", "Bu eşya tamamlandığı an Ejder/Hiçlik Kurtçukları etrafında savaş ara."),
    ("Do not recall with unspent gold while missing a full wave under turret.", "Minyon dalgasını kuleye itmeden cebindeki altınla erken üsse dönme."),
]
_TR_TIP_EXACT = dict(TR_COACH_TIP_REPLACEMENTS)


def _translate_tip_tr(tip: Dict[str, str]) -> Dict[str, str]:
    out = dict(tip)
    for k in ("when_to_buy", "how_to_use", "mistake_to_avoid"):
        val = out.get(k, "")
        if val in _TR_TIP_EXACT:
            out[k] = _TR_TIP_EXACT[val]
        elif val.startswith("Slot ") and "rush (build Lost Chapter" in val:
            slot_num = val.split()[1]
            out[k] = f"{slot_num}. slotta önceliklendir (koridor temposu için ilk dönüşte Kayıp Cilt/Mana al)."
        elif val.startswith("Slot ") and "capstone once you already" in val:
            slot_num = val.split()[1]
            out[k] = f"Çarpan tabanını kurduktan sonra {slot_num}. slotta güç patlaması olarak al."
        elif val.startswith("Recommended at Buy Order #"):
            out[k] = "Belirtilen satın alma sırasındaki çekirdek güç eşiğinde tamamla."
    return out


def _localize_coach_blueprint(
    out: Dict[str, Any],
    bkey: str,
    items_map: Dict[str, str],
    champs_map: Dict[str, Any],
    runes_map: Dict[str, str],
) -> None:
    """Localizes coach_blueprint phases, matchup survival summaries, breakpoints, and per-item coach_tip cards."""
    bundle = COACH_BLUEPRINT_I18N.get(bkey, COACH_BLUEPRINT_I18N["en"])
    phase_titles = bundle.get("phases", {})
    verdicts = bundle.get("verdicts", {})

    for var in out.get("variations") or []:
        for it in var.get("items") or []:
            tip = it.get("coach_tip")
            if isinstance(tip, dict) and bkey == "tr":
                it["coach_tip"] = _translate_tip_tr(tip)

    cb = out.get("coach_blueprint")
    if not isinstance(cb, dict):
        return

    if bkey == "tr":
        cards = cb.get("item_coach_cards")
        if isinstance(cards, dict):
            cb["item_coach_cards"] = {k: _translate_tip_tr(v) for k, v in cards.items() if isinstance(v, dict)}

    ma = cb.get("matchup_analysis")
    if isinstance(ma, dict):
        okey = str(ma.get("opponent_key") or "")
        if okey and okey in champs_map:
            ma["opponent_name"] = champs_map[okey].get("name", ma.get("opponent_name"))
        vcode = str(ma.get("survival_verdict") or "")
        if vcode in verdicts:
            ma["survival_verdict_label"] = verdicts[vcode]
        if bkey == "tr":
            oname = ma.get("opponent_name") or okey
            if vcode == "LETHAL_RISK":
                ma["lane_rule"] = bundle["survival_lethal"].format(
                    opp=oname,
                    combo=round(float(ma.get("enemy_lvl6_combo", 0))),
                    hp=round(float(ma.get("my_lvl6_hp", 0))),
                )
            elif vcode == "CAUTION":
                ma["lane_rule"] = bundle["survival_caution"].format(
                    opp=oname,
                    combo=round(float(ma.get("enemy_lvl6_combo", 0))),
                )
            else:
                ma["lane_rule"] = bundle["survival_safe"].format(
                    opp=oname,
                    margin=round(float(ma.get("survival_margin_lvl6", 0))),
                )

    bp = cb.get("penetration_breakpoint")
    if isinstance(bp, dict) and bkey == "tr":
        val = round(float(bp.get("threshold", 40)))
        bp["note"] = bundle["bp_mr"].format(val=val) if bp.get("stat") == "MR" else bundle["bp_armor"].format(val=val)

    def _loc_item_name(it_dict: Optional[Dict[str, Any]]) -> None:
        if not isinstance(it_dict, dict):
            return
        iid = str(it_dict.get("item_id") or "")
        if bkey == "tr" and iid in TR_COMPONENT_NAMES:
            it_dict["name"] = TR_COMPONENT_NAMES[iid]
        elif iid in items_map:
            it_dict["name"] = items_map[iid]

    for ph in cb.get("phases") or []:
        pkey = str(ph.get("phase_key") or "")
        if pkey in phase_titles:
            ph["title"] = phase_titles[pkey]
        for it in ph.get("items") or []:
            _loc_item_name(it)
        _loc_item_name(ph.get("sit_on_component"))

        hr = ph.get("highlight_rune")
        if isinstance(hr, dict) and str(hr.get("key") or "") in runes_map:
            hr["name"] = runes_map[str(hr["key"])]

        if bkey == "tr":
            if pkey == "lane_start":
                if isinstance(ma, dict) and ma.get("lane_rule"):
                    ph["tactical_rule"] = ma["lane_rule"]
                else:
                    lp = out.get("lane_plan") or {}
                    ph["tactical_rule"] = bundle["lane_default"].format(
                        starter=lp.get("starter_name", "Başlangıç Eşyası"),
                        skill=lp.get("skill_order", "Q > E > W"),
                    )
            elif pkey == "first_recall":
                ph_items = ph.get("items") or []
                rec = ph_items[0] if ph_items else {"name": "Çekirdek Bileşen", "gold_total": 1200}
                sit = ph.get("sit_on_component")
                if isinstance(sit, dict):
                    ph["tactical_rule"] = bundle["sit_on_rule"].format(
                        recall=rec.get("name"),
                        rg=rec.get("gold_total", 1200),
                        sit=sit.get("name"),
                        sg=sit.get("gold_total", 800),
                    )
                else:
                    ph["tactical_rule"] = bundle["recall_only_rule"].format(
                        recall=rec.get("name"),
                        rg=rec.get("gold_total", 1200),
                    )
            elif pkey == "two_item_core":
                core_gold = sum(int(i.get("gold_total", 0)) for i in (ph.get("items") or []) if not i.get("is_boot"))
                ph["tactical_rule"] = bundle["core_rule"].format(gold=core_gold)
            elif pkey == "late_breakpoints":
                skey = ph.get("state_rule_key")
                if skey == "ahead_bounty_protect":
                    ph["tactical_rule"] = bundle["ahead_rule"]
                elif skey == "behind_comeback":
                    ph["tactical_rule"] = bundle["behind_rule"]
                elif isinstance(bp, dict) and bp.get("note"):
                    ph["tactical_rule"] = bp["note"]
