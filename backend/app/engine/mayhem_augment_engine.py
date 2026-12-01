from typing import Any, Dict, List, Optional

CDRAGON_GLOBAL_ASSETS = (
    "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/assets"
)

AUGMENT_LEVEL_SLOTS: List[int] = [1, 3, 7, 11, 15]

# Curated catalog of 25 HTTP-200 verified official Riot KIWI (ARAM: Mayhem) Augments
VERIFIED_MAYHEM_AUGMENTS: List[Dict[str, Any]] = [
    # --- PRISMATIC TIER ---
    {
        "augment_id": 1058,
        "api_name": "ARAM_MysticPunch",
        "rarity": "Prismatic",
        "name_en": "Mystic Punch",
        "name_tr": "Mistik Yumruk",
        "icon_rel": "ux/cherry/augments/icons/mysticpunch_small.png",
        "subclasses": ["onhit_duelist", "bruiser_diver", "onhit_marksman", "ap_bruiser"],
        "item_synergy_ids": ["3153", "3078", "3124", "3115", "6610"],
        "reason_en": "Basic attacks refund remaining ability cooldowns on hit, enabling nonstop dash/spell loops.",
        "reason_tr": "Düz vuruşlar yetenek bekleme sürelerini azaltır; kesintisiz atılma ve isabet döngüsü kurar.",
    },
    {
        "augment_id": 1081,
        "api_name": "ARAM_TapDancer",
        "rarity": "Prismatic",
        "name_en": "Tap Dancer",
        "name_tr": "Step Dansı",
        "icon_rel": "ux/cherry/augments/icons/tapdancer_small.png",
        "subclasses": ["crit_marksman", "onhit_marksman", "onhit_duelist"],
        "item_synergy_ids": ["3085", "3046", "6672", "3153", "3032"],
        "reason_en": "Converts movement speed into uncapped attack speed stacks in extended Howling Abyss fights.",
        "reason_tr": "Hareket hızını saldırı hızına dönüştürerek ARAM takım savaşlarında üst sınırı aşan DPS verir.",
    },
    {
        "augment_id": 1006,
        "api_name": "ARAM_BladeWaltz",
        "rarity": "Prismatic",
        "name_en": "Blade Waltz",
        "name_tr": "Kılıç Valsi",
        "icon_rel": "ux/cherry/augments/icons/bladewaltz_small.png",
        "subclasses": ["bruiser_diver", "onhit_duelist", "ad_assassin", "ap_assassin"],
        "item_synergy_ids": ["3153", "6692", "6698", "6610", "3146"],
        "reason_en": "Grants untargetable multi-strike gap-close applying on-hit effects directly onto backline carries.",
        "reason_tr": "Hedef alınamaz çoklu vuruş atılmasıyla arka saflara anında girip isabet etkilerini tetikler.",
    },
    {
        "augment_id": 1048,
        "api_name": "ARAM_JeweledGauntlet",
        "rarity": "Prismatic",
        "name_en": "Jeweled Gauntlet",
        "name_tr": "Mücevherli Eldiven",
        "icon_rel": "ux/cherry/augments/icons/jeweledgauntlet_small.png",
        "subclasses": ["burst_control_mage", "artillery_poke_mage", "ap_assassin", "mage_poke_support", "spell_caster_adc"],
        "item_synergy_ids": ["3089", "4645", "6655", "3508", "3031"],
        "reason_en": "Allows abilities to critically strike, multiplying burst combos when paired with high AP/AD.",
        "reason_tr": "Yeteneklerin kritik vuruş yapmasını sağlar; yüksek AP/AD eşyalarıyla tek kombo hasarını katlar.",
    },
    {
        "augment_id": 1030,
        "api_name": "ARAM_Eureka",
        "rarity": "Prismatic",
        "name_en": "Eureka",
        "name_tr": "Evreka!",
        "icon_rel": "ux/cherry/augments/icons/eureka_small.png",
        "subclasses": ["battlemage_roamage", "burst_control_mage", "enchanter_support", "ap_bruiser"],
        "item_synergy_ids": ["2503", "3089", "3003", "4629", "6617"],
        "reason_en": "Converts Ability Power directly into huge Ability Haste for relentless spell uptime.",
        "reason_tr": "Sahip olunan Yetenek Gücünü yüksek Yetenek Hızına çevirerek sürekli yetenek rotasyonu sunar.",
    },
    {
        "augment_id": 1041,
        "api_name": "ARAM_Goliath",
        "rarity": "Prismatic",
        "name_en": "Goliath",
        "name_tr": "Izbandut",
        "icon_rel": "ux/cherry/augments/icons/goliath_small.png",
        "subclasses": ["vanguard_tank", "juggernaut", "engage_tank_support"],
        "item_synergy_ids": ["3084", "2501", "3083", "6665", "3068"],
        "reason_en": "Boosts bonus Health and Adaptive Force by percentage, scaling Heartsteel & frontline durability.",
        "reason_tr": "Maksimum canı ve değişken kuvveti yüzdesel artırarak ön safta devleşme ve Çelikyürek sinerjisi kurar.",
    },
    {
        "augment_id": 1018,
        "api_name": "ARAM_CourageoftheColossus",
        "rarity": "Prismatic",
        "name_en": "Courage of the Colossus",
        "name_tr": "Heyulanın Cesareti",
        "icon_rel": "ux/cherry/augments/icons/courageofthecolossus_small.png",
        "subclasses": ["vanguard_tank", "engage_tank_support"],
        "item_synergy_ids": ["3190", "2502", "3075", "6662", "6664"],
        "reason_en": "Grants a massive resetting shield whenever hard crowd control lands on clustered ARAM enemies.",
        "reason_tr": "Toplu ARAM savaşlarında kitle kontrolü uyguladığında dev bir kalkan kazandırır.",
    },
    {
        "augment_id": 2010,
        "api_name": "ARAM_DoubleTap",
        "rarity": "Prismatic",
        "name_en": "Dual Wield / Double Tap",
        "name_tr": "Çifte İsabet",
        "icon_rel": "ux/cherry/augments/icons/dualwield_small.png",
        "subclasses": ["onhit_marksman", "crit_marksman", "onhit_duelist"],
        "item_synergy_ids": ["3124", "3153", "6672", "3302", "3091"],
        "reason_en": "Fires an additional mini-bolt alongside basic attacks, doubling on-hit trigger cadence.",
        "reason_tr": "Her düz vuruşla ek atış yaparak isabet etkili eşya pasiflerini iki kat hızlı tetikler.",
    },
    # --- GOLD TIER ---
    {
        "augment_id": 1002,
        "api_name": "ARAM_ApexInventor",
        "rarity": "Gold",
        "name_en": "Apex Inventor",
        "name_tr": "Dâhi Mucit",
        "icon_rel": "ux/cherry/augments/icons/apexinventor_small.png",
        "subclasses": ["vanguard_tank", "engage_tank_support", "bruiser_diver", "juggernaut", "burst_control_mage"],
        "item_synergy_ids": ["3084", "2502", "6610", "6692", "6655", "3157"],
        "reason_en": "Grants massive Item Haste so Heartsteel, Unending Despair, Sundered Sky, and Eclipse reset rapidly.",
        "reason_tr": "Eşya bekleme hızını katlayarak Çelikyürek, Yarılmış Gökyüzü ve Zhonya'yı çok sık tetikletir.",
    },
    {
        "augment_id": 1129,
        "api_name": "ARAM_Marksmage",
        "rarity": "Gold",
        "name_en": "Marksmage",
        "name_tr": "Efsunlu Saldırılar",
        "icon_rel": "ux/cherry/augments/icons/marksmage_small.png",
        "subclasses": ["ap_bruiser", "ap_assassin", "onhit_marksman"],
        "item_synergy_ids": ["3115", "3100", "2510", "3089", "3146"],
        "reason_en": "Adds 100% AP scaling directly onto basic attacks for lethal weave-in trades.",
        "reason_tr": "Düz vuruşlara yüksek Yetenek Gücü oranı ekleyerek kombo aralarındaki vuruşları ölümcül kılar.",
    },
    {
        "augment_id": 1390,
        "api_name": "ARAM_PhenomenalEvil",
        "rarity": "Gold",
        "name_en": "Phenomenal Evil",
        "name_tr": "Acayip Kötülük",
        "icon_rel": "ux/cherry/augments/icons/aram_phenomenalevil_small.png",
        "custom_path": "ux/kiwi/augments/icons/aram_phenomenalevil_small.png",
        "subclasses": ["battlemage_roamage", "artillery_poke_mage", "burst_control_mage", "mage_poke_support"],
        "item_synergy_ids": ["2503", "6653", "3089", "4628"],
        "reason_en": "Permanently stacks Ability Power whenever spells hit enemies in nonstop 5v5 lane skirmishes.",
        "reason_tr": "Tek koridor savaşlarında rakiplere yetenek isabet ettirdikçe kalıcı Yetenek Gücü biriktirir.",
    },
    {
        "augment_id": 1113,
        "api_name": "ARAM_SkilledSniper",
        "rarity": "Gold",
        "name_en": "Skilled Sniper",
        "name_tr": "Yetenekli Keskin Nişancı",
        "icon_rel": "ux/cherry/augments/icons/skilledsniper_small.png",
        "subclasses": ["artillery_poke_mage", "mage_poke_support", "spell_caster_adc"],
        "item_synergy_ids": ["4628", "6655", "2503", "3004", "6694"],
        "reason_en": "Refunds 80% of basic spell cooldown when hitting long-range poke shots across the bridge.",
        "reason_tr": "Uzun menzilden yetenek isabet ettirdiğinde temel bekleme süresinin %80'ini anında iade eder.",
    },
    {
        "augment_id": 1084,
        "api_name": "ARAM_ThreadtheNeedle",
        "rarity": "Gold",
        "name_en": "Thread the Needle",
        "name_tr": "İğne Deliğinden",
        "icon_rel": "ux/cherry/augments/icons/threadtheneedle_small.png",
        "subclasses": ["ad_assassin", "crit_marksman", "spell_caster_adc", "burst_control_mage"],
        "item_synergy_ids": ["3036", "3135", "6694", "3071", "3302"],
        "reason_en": "Grants dual % Armor and % Magic Penetration so carries melt frontlines without delaying spikes.",
        "reason_tr": "Çift yönlü % Zırh ve Büyü Delme kazandırarak ön saf tanklarını kolayca eritir.",
    },
    {
        "augment_id": 1141,
        "api_name": "ARAM_AllForYou",
        "rarity": "Gold",
        "name_en": "All For You",
        "name_tr": "Hepsi Senin İçin",
        "icon_rel": "ux/cherry/augments/icons/allforyou_small.png",
        "subclasses": ["enchanter_support"],
        "item_synergy_ids": ["6617", "3107", "6621", "6620", "3504"],
        "reason_en": "Amplifies healing and shielding on teammates, turning Moonstone & Redemption into huge team saves.",
        "reason_tr": "Takım arkadaşlarına verilen iyileştirme ve kalkanları %30 güçlendirerek takım savaşını çevirir.",
    },
    {
        "augment_id": 1118,
        "api_name": "ARAM_CriticalHealing",
        "rarity": "Gold",
        "name_en": "Critical Healing",
        "name_tr": "Kritik İyileştirme",
        "icon_rel": "ux/cherry/augments/icons/criticalhealing_small.png",
        "subclasses": ["enchanter_support", "juggernaut", "vanguard_tank"],
        "item_synergy_ids": ["6617", "3107", "3065", "6610", "2517"],
        "reason_en": "Allows healing and shielding effects to critically strike for clutch survival.",
        "reason_tr": "İyileştirme ve kalkan etkilerinin kritik güçle uygulanmasını sağlar.",
    },
    {
        "augment_id": 1013,
        "api_name": "ARAM_CelestialBody",
        "rarity": "Gold",
        "name_en": "Celestial Body",
        "name_tr": "Semavi Beden",
        "icon_rel": "ux/cherry/augments/icons/celestialbody_small.png",
        "subclasses": ["vanguard_tank", "engage_tank_support", "juggernaut"],
        "item_synergy_ids": ["3084", "3083", "3068", "6665"],
        "reason_en": "Injects huge flat Health right away so frontline divers survive poke early.",
        "reason_tr": "Yüksek sabit can sağlayarak ön safların erken dürtmeye karşı dayanıklılığını artırır.",
    },
    {
        "augment_id": 1029,
        "api_name": "ARAM_EtherealWeapon",
        "rarity": "Gold",
        "name_en": "Ethereal Weapon",
        "name_tr": "Olağandışı Silah",
        "icon_rel": "ux/cherry/augments/icons/etherealweapon_small.png",
        "subclasses": ["spell_caster_adc", "onhit_duelist", "ap_bruiser", "bruiser_diver"],
        "item_synergy_ids": ["3153", "3115", "3078", "3004", "3100"],
        "reason_en": "Makes abilities apply On-Hit item effects from Blade of the Ruined King, Lich Bane, or Trinity.",
        "reason_tr": "Yeteneklerin de Mahvolmuş Kralın Kılıcı, Üçlü Kuvvet ve Lich Boğan isabetlerini uygulamasını sağlar.",
    },
    # --- SILVER TIER ---
    {
        "augment_id": 1022,
        "api_name": "ARAM_Deft",
        "rarity": "Silver",
        "name_en": "Deft",
        "name_tr": "Eli Çabuk",
        "icon_rel": "ux/cherry/augments/icons/deft_small.png",
        "subclasses": ["onhit_duelist", "crit_marksman", "onhit_marksman"],
        "item_synergy_ids": ["3153", "6672", "3032", "3124", "3091"],
        "reason_en": "Injects a huge Attack Speed spike early before second item completion.",
        "reason_tr": "İkinci eşya tamamlanmadan yüksek Saldırı Hızı eşiği kazandırır.",
    },
    {
        "augment_id": 1007,
        "api_name": "ARAM_BluntForce",
        "rarity": "Silver",
        "name_en": "Blunt Force",
        "name_tr": "Kaba Kuvvet",
        "icon_rel": "ux/cherry/augments/icons/bluntforce_small.png",
        "subclasses": ["ad_assassin", "bruiser_diver", "juggernaut", "spell_caster_adc"],
        "item_synergy_ids": ["6692", "3078", "6610", "3142", "3031"],
        "reason_en": "Increases total Attack Damage by 15%, amplifying every physical ability ratio.",
        "reason_tr": "Toplam AD değerini %15 artırarak tüm fiziksel yetenek oranlarını güçlendirir.",
    },
    {
        "augment_id": 1097,
        "api_name": "ARAM_WitchfulThinking",
        "rarity": "Silver",
        "name_en": "Witchful Thinking",
        "name_tr": "Abra Kadabra",
        "icon_rel": "ux/cherry/augments/icons/witchfulthinking_small.png",
        "subclasses": ["burst_control_mage", "artillery_poke_mage", "battlemage_roamage", "ap_assassin", "mage_poke_support"],
        "item_synergy_ids": ["3089", "6655", "2503", "4645"],
        "reason_en": "Provides early flat AP so waveclear and poke land hard from Level 3.",
        "reason_tr": "Seviye 3 başlangıcından itibaren yüksek AP sağlayarak dürtme ve minyon temizliğini öne çeker.",
    },
    {
        "augment_id": 1170,
        "api_name": "ARAM_ScopedWeapons",
        "rarity": "Silver",
        "name_en": "Scoped Weapons",
        "name_tr": "Dürbünlü Silahlar",
        "icon_rel": "ux/cherry/augments/icons/scopedweapons_small.png",
        "subclasses": ["crit_marksman", "onhit_marksman", "onhit_duelist", "spell_caster_adc"],
        "item_synergy_ids": ["3094", "3085", "3032", "3153"],
        "reason_en": "Extends auto-attack range cleanly for safer spacing on the narrow ARAM lane.",
        "reason_tr": "Düz vuruş menzilini uzatarak dar ARAM koridorunda çok daha güvenli pozisyon alma imkânı sunar.",
    },
    {
        "augment_id": 1037,
        "api_name": "ARAM_FirstAidKit",
        "rarity": "Silver",
        "name_en": "First-Aid Kit",
        "name_tr": "İlk Yardım Seti",
        "icon_rel": "ux/cherry/augments/icons/firstaidkit_small.png",
        "subclasses": ["enchanter_support"],
        "item_synergy_ids": ["6617", "3107", "6621", "3504"],
        "reason_en": "Adds strong flat Heal & Shield Power for low-cost Silver value.",
        "reason_tr": "Gümüş aşamada doğrudan yüksek İyileştirme ve Kalkan Gücü ekler.",
    },
    {
        "augment_id": 1080,
        "api_name": "ARAM_TankItOrLeaveIt",
        "rarity": "Silver",
        "name_en": "Tank It Or Leave It",
        "name_tr": "Ya Tankla Ya Terk Et",
        "icon_rel": "ux/cherry/augments/icons/tankitorleaveit_small.png",
        "subclasses": ["vanguard_tank", "engage_tank_support"],
        "item_synergy_ids": ["3075", "3068", "6665", "3190"],
        "reason_en": "Allows tank damage reductions and defensive spikes to hold against heavy carry crits.",
        "reason_tr": "Yüksek hasarlı taşıyıcıların kritik vuruşlarına karşı savunma direncini güçlendirir.",
    },
    {
        "augment_id": 1181,
        "api_name": "ARAM_HeavyHitter",
        "rarity": "Silver",
        "name_en": "Heavy Hitter",
        "name_tr": "Eli Ağır",
        "icon_rel": "ux/cherry/augments/icons/heavyhitter_small.png",
        "subclasses": ["juggernaut", "vanguard_tank", "bruiser_diver"],
        "item_synergy_ids": ["3084", "3748", "3053", "6610"],
        "reason_en": "Adds bonus physical damage scaling with Max Health on every melee strike.",
        "reason_tr": "Maksimum canın yüzdesine göre her düz vuruşa ek fiziksel hasar ekler.",
    },
    {
        "augment_id": 1138,
        "api_name": "ARAM_Goredrink",
        "rarity": "Silver",
        "name_en": "Goredrink",
        "name_tr": "Kana Kana",
        "icon_rel": "ux/cherry/augments/icons/goredrink_small.png",
        "subclasses": ["bruiser_diver", "juggernaut", "onhit_duelist", "ap_bruiser"],
        "item_synergy_ids": ["3153", "2517", "6610", "3074"],
        "reason_en": "Grants Omnivamp to sustain through constant ARAM poke without recalling.",
        "reason_tr": "Üsse dönüşün olmadığı ARAM ortamında Mutlak Sömürü ile sürekli can yeniler.",
    },
]


def _augment_icon_url(aug: Dict[str, Any]) -> str:
    rel = aug.get("custom_path") or aug["icon_rel"]
    return f"{CDRAGON_GLOBAL_ASSETS}/{rel}"


class MayhemAugmentEngine:
    """
    Deterministic ARAM: Mayhem (KIWI) 5-Augment recommendation engine for Levels 1, 3, 7, 11, and 15.
    Replaces standard Summoner's Rift runes when game_map == 'aram_mayhem'.
    """

    @classmethod
    def recommend_augments(
        cls,
        champion_key: str,
        profile: Dict[str, Any],
        items: List[Dict[str, Any]],
        playstyle: str = "burst",
        lang: str = "tr_TR",
    ) -> Dict[str, Any]:
        is_tr = str(lang or "tr_TR").lower().startswith("tr")
        subclass = str(profile.get("subclass") or "")
        item_ids = {str(i.get("item_id", "")) for i in items}
        tags = set(profile.get("tags") or [])

        # Infer fallback subclass if profile came from an unrecognized test fixture
        if not subclass:
            if profile.get("is_tank"):
                subclass = "vanguard_tank"
            elif profile.get("is_aa_onhit_mage") or (profile.get("is_ad_user") and profile.get("has_onhit_kit")):
                subclass = "onhit_duelist"
            elif profile.get("is_marksman"):
                subclass = "crit_marksman"
            elif profile.get("is_ap_user") and "Assassin" in tags:
                subclass = "ap_assassin"
            elif profile.get("is_ap_user"):
                subclass = "burst_control_mage"
            elif "Assassin" in tags:
                subclass = "ad_assassin"
            else:
                subclass = "bruiser_diver"

        scored: List[tuple[float, Dict[str, Any]]] = []
        for aug in VERIFIED_MAYHEM_AUGMENTS:
            sc = 10.0
            if subclass in aug["subclasses"]:
                rank_idx = aug["subclasses"].index(subclass)
                sc += 60.0 - rank_idx * 8.0
            matched_items = item_ids & set(aug.get("item_synergy_ids") or [])
            sc += len(matched_items) * 18.0
            if playstyle == "dps" and aug["rarity"] == "Prismatic" and aug["augment_id"] in (1081, 2010, 1058):
                sc += 12.0
            elif playstyle == "burst" and aug["augment_id"] in (1048, 1006, 1007):
                sc += 10.0
            elif playstyle == "balanced" and aug["augment_id"] in (1041, 1018, 1138, 1080):
                sc += 10.0
            scored.append((sc, aug))

        scored.sort(key=lambda pair: (pair[0], pair[1]["rarity"] == "Prismatic"), reverse=True)

        # Pick 5 distinct augments in realistic tier spread: 1-2 Prismatic, 2 Gold, 1-2 Silver
        picked: List[Dict[str, Any]] = []
        picked_ids = set()
        desired_tiers = ["Prismatic", "Gold", "Gold", "Silver", "Prismatic"]

        for slot_idx, target_tier in enumerate(desired_tiers):
            level = AUGMENT_LEVEL_SLOTS[slot_idx]
            match = next(
                (a for _, a in scored if a["augment_id"] not in picked_ids and a["rarity"] == target_tier),
                None,
            )
            if match is None:
                match = next((a for _, a in scored if a["augment_id"] not in picked_ids), scored[0][1])
            picked_ids.add(match["augment_id"])
            picked.append(
                {
                    "slot_index": slot_idx + 1,
                    "unlock_level": level,
                    "augment_id": match["augment_id"],
                    "api_name": match["api_name"],
                    "rarity": match["rarity"],
                    "name": match["name_tr"] if is_tr else match["name_en"],
                    "icon_url": _augment_icon_url(match),
                    "reason": match["reason_tr"] if is_tr else match["reason_en"],
                }
            )

        rules_note = (
            "ARAM: Mayhem'de standart rünler ve Bitkinlik kapalıdır; 5 eklenti Seviye 1, 3, 7, 11 ve 15'te yalnızca üsse ölü döndüğünde seçilir."
            if is_tr
            else "Standard runes and Exhaust are disabled in ARAM: Mayhem; draft 5 permanent Augments at Levels 1, 3, 7, 11, and 15 upon death."
        )

        return {
            "mode": "aram_mayhem",
            "runes_disabled": True,
            "exhaust_disabled": True,
            "rules_note": rules_note,
            "slots": picked,
        }
