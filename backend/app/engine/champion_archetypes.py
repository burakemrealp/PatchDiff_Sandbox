from typing import Any, Dict, List, Optional, Tuple

from app.core.versioning import build_item_icon_url

# Canonical 16 League of Legends Gameplay Subclasses
SUBCLASS_LABELS: Dict[str, str] = {
    "onhit_duelist": "On-Hit Duelist / Skirmisher",
    "bruiser_diver": "AD Bruiser / Diver",
    "juggernaut": "Juggernaut Fighter",
    "ad_assassin": "AD Assassin",
    "crit_marksman": "Crit & Attack Speed Marksman",
    "onhit_marksman": "On-Hit Marksman",
    "spell_caster_adc": "Spell-Caster Marksman",
    "burst_control_mage": "Burst / Control Mage",
    "artillery_poke_mage": "Artillery / Poke Mage",
    "battlemage_roamage": "Battle Mage / Sustained AP",
    "ap_assassin": "Mobile AP Assassin",
    "ap_bruiser": "AP Fighter / Bruiser",
    "vanguard_tank": "Frontline Vanguard Tank",
    "enchanter_support": "Enchanter Support",
    "engage_tank_support": "Engage Tank Support",
    "mage_poke_support": "Mage / Poke Support",
}

# Verified item sets shared dynamically across subclasses (filtered by live ItemSnapshot & game_map)
ENCHANTER_ITEM_IDS = {
    "6617",  # Moonstone Renewer
    "6616",  # Staff of Flowing Water
    "3504",  # Ardent Censer
    "6620",  # Echoes of Helia
    "6621",  # Dawncore
    "3107",  # Redemption
    "3222",  # Mikael's Blessing
    "2065",  # Shurelya's Battlesong
    "4005",  # Imperial Mandate
    "3190",  # Locket of the Iron Solari
    "2524",  # Bandlepipes
    "3165",  # Morellonomicon
    "3116",  # Rylai's Crystal Scepter
    "3157",  # Zhonya's Hourglass
}

SUPPORT_ONLY_ITEM_IDS = {
    "2065",  # Shurelya's Battlesong
    "3050",  # Zeke's Convergence
    "3107",  # Redemption
    "3109",  # Knight's Vow
    "3190",  # Locket of the Iron Solari
    "3222",  # Mikael's Blessing
    "3504",  # Ardent Censer
    "4005",  # Imperial Mandate
    "6616",  # Staff of Flowing Water
    "6617",  # Moonstone Renewer
    "6620",  # Echoes of Helia
    "6621",  # Dawncore
    "2524",  # Bandlepipes
}

# High-Elo Ranked archetype metadata & signature dynamic item anchors for all 173 Riot 16.23.1 champions
# tuple format: (subclass, damage_type, default_role, skill_order, core_items)
#   damage_type: "physical" | "magic" | "mixed"
_RAW_173: Dict[str, Tuple[str, str, str, str, Tuple[str, ...]]] = {
    "Aatrox": ("juggernaut", "physical", "top", "Q > E > W", ("6692", "6610", "3071", "3053", "6333", "3161")),
    "Ahri": ("burst_control_mage", "magic", "mid", "Q > W > E", ("2503", "3118", "4645", "3089", "3157", "3135")),
    "Akali": ("ap_assassin", "magic", "mid", "Q > E > W", ("3146", "3100", "4646", "4645", "3089", "3157")),
    "Akshan": ("crit_marksman", "physical", "mid", "Q > E > W", ("3032", "6676", "3031", "3094", "3036", "6673")),
    "Alistar": ("engage_tank_support", "magic", "support", "W > Q > E", ("3190", "3050", "3109", "2524", "3075", "3110")),
    "Ambessa": ("bruiser_diver", "physical", "top", "Q > E > W", ("6692", "6610", "3161", "6333", "3053", "3071")),
    "Amumu": ("vanguard_tank", "magic", "jungle", "E > Q > W", ("3068", "6664", "6653", "3075", "8020", "6665")),
    "Anivia": ("battlemage_roamage", "magic", "mid", "Q > E > W", ("6657", "3003", "6653", "3089", "3157", "3135")),
    "Annie": ("burst_control_mage", "magic", "mid", "Q > W > E", ("3118", "6655", "4645", "4646", "3089", "3135")),
    "Aphelios": ("crit_marksman", "physical", "adc", "Q > W > E", ("3032", "6676", "3031", "3036", "3085", "3072")),
    "Ashe": ("crit_marksman", "physical", "adc", "W > Q > E", ("6672", "3032", "3046", "3031", "3036", "3072")),
    "AurelionSol": ("battlemage_roamage", "magic", "mid", "Q > E > W", ("3116", "2503", "6653", "3089", "3135", "3157")),
    "Aurora": ("burst_control_mage", "magic", "mid", "Q > E > W", ("3118", "6655", "4645", "3089", "3157", "3135")),
    "Azir": ("ap_bruiser", "magic", "mid", "W > Q > E", ("3115", "6653", "4645", "3089", "3157", "3135")),
    "Bard": ("engage_tank_support", "magic", "support", "Q > W > E", ("3190", "3742", "3110", "3107", "2065", "4005")),
    "Belveth": ("onhit_duelist", "physical", "jungle", "Q > E > W", ("6672", "6631", "3153", "3091", "6333", "3026")),
    "Blitzcrank": ("engage_tank_support", "magic", "support", "Q > E > W", ("3190", "3050", "3109", "3110", "2524", "3075")),
    "Brand": ("mage_poke_support", "magic", "support", "W > Q > E", ("6653", "3116", "2503", "4645", "3165", "3135")),
    "Braum": ("engage_tank_support", "magic", "support", "Q > E > W", ("3190", "3109", "3050", "3075", "3110", "4401")),
    "Briar": ("bruiser_diver", "physical", "jungle", "W > Q > E", ("3153", "6610", "3071", "3748", "6333", "3053")),
    "Caitlyn": ("crit_marksman", "physical", "adc", "Q > W > E", ("3032", "6676", "3031", "3094", "3036", "3072")),
    "Camille": ("bruiser_diver", "physical", "top", "Q > E > W", ("3078", "3074", "6610", "3053", "6333", "3026")),
    "Cassiopeia": ("battlemage_roamage", "magic", "mid", "E > Q > W", ("3003", "3116", "6653", "4629", "3089", "3135")),
    "Chogath": ("vanguard_tank", "magic", "top", "E > Q > W", ("3084", "6664", "3068", "3116", "6665", "3075")),
    "Corki": ("spell_caster_adc", "physical", "adc", "Q > E > W", ("3078", "3004", "3031", "3094", "3036", "3072")),
    "Darius": ("juggernaut", "physical", "top", "Q > E > W", ("6631", "3078", "3053", "3742", "3071", "6333")),
    "Diana": ("ap_assassin", "magic", "mid", "Q > W > E", ("3115", "6653", "3100", "4646", "3157", "3089")),
    "DrMundo": ("vanguard_tank", "mixed", "top", "Q > E > W", ("3084", "3083", "2501", "6664", "3065", "3075")),
    "Draven": ("crit_marksman", "physical", "adc", "Q > W > E", ("3072", "6676", "3031", "3036", "3094", "3026")),
    "Ekko": ("ap_assassin", "magic", "mid", "Q > E > W", ("3152", "3100", "4645", "3089", "3157", "3135")),
    "Elise": ("ap_assassin", "magic", "jungle", "Q > W > E", ("4646", "4645", "3157", "3089", "3135", "3100")),
    "Evelynn": ("ap_assassin", "magic", "jungle", "Q > E > W", ("3100", "3089", "4645", "4646", "3135", "3102")),
    "Ezreal": ("spell_caster_adc", "physical", "adc", "Q > E > W", ("3078", "3004", "3161", "6694", "3153", "3026")),
    "Fiddlesticks": ("burst_control_mage", "magic", "jungle", "W > Q > E", ("3118", "4645", "3157", "3135", "3089", "3102")),
    "Fiora": ("bruiser_diver", "physical", "top", "Q > E > W", ("3074", "3078", "6692", "6333", "3161", "3026")),
    "Fizz": ("ap_assassin", "magic", "mid", "E > W > Q", ("3100", "4646", "3157", "3089", "3135", "4645")),
    "Galio": ("vanguard_tank", "magic", "mid", "Q > W > E", ("6664", "3152", "4633", "3157", "3075", "8020")),
    "Gangplank": ("crit_marksman", "physical", "top", "Q > E > W", ("3078", "6676", "3031", "3036", "3161", "3142")),
    "Garen": ("juggernaut", "physical", "top", "E > Q > W", ("6631", "3046", "3031", "3742", "3053", "3033")),
    "Gnar": ("juggernaut", "physical", "top", "Q > W > E", ("3078", "3071", "3053", "3181", "3091", "3143")),
    "Gragas": ("ap_bruiser", "magic", "top", "Q > E > W", ("6657", "3100", "4629", "3157", "3089", "3137")),
    "Graves": ("ad_assassin", "physical", "jungle", "Q > E > W", ("3142", "6676", "3036", "3031", "6673", "3814")),
    "Gwen": ("ap_bruiser", "magic", "top", "Q > E > W", ("3115", "2510", "4633", "3089", "3157", "3135")),
    "Hecarim": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("3161", "3071", "6692", "6333", "3156", "3053")),
    "Heimerdinger": ("burst_control_mage", "magic", "top", "Q > W > E", ("2503", "6653", "3116", "4645", "3157", "3089")),
    "Hwei": ("artillery_poke_mage", "magic", "mid", "Q > E > W", ("2503", "6655", "4628", "6653", "3089", "3137")),
    "Illaoi": ("juggernaut", "physical", "top", "Q > E > W", ("6610", "3071", "3053", "6662", "3065", "6333")),
    "Irelia": ("onhit_duelist", "physical", "top", "Q > E > W", ("3153", "3091", "3181", "6610", "3053", "6333")),
    "Ivern": ("enchanter_support", "magic", "jungle", "E > Q > W", ("6617", "4629", "6616", "3107", "6621", "3165")),
    "Janna": ("enchanter_support", "magic", "support", "E > W > Q", ("6617", "3107", "6621", "2065", "3222", "3504")),
    "JarvanIV": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("6692", "6610", "3071", "6333", "3156", "3026")),
    "Jax": ("bruiser_diver", "physical", "top", "W > E > Q", ("3078", "6610", "3153", "3053", "3157", "6333")),
    "Jayce": ("ad_assassin", "physical", "top", "Q > W > E", ("3142", "3004", "6692", "6694", "3814", "6695")),
    "Jhin": ("crit_marksman", "physical", "adc", "Q > W > E", ("3095", "6676", "3031", "3094", "3036", "3072")),
    "Jinx": ("crit_marksman", "physical", "adc", "Q > W > E", ("3032", "3085", "3031", "3036", "3094", "3072")),
    "KSante": ("vanguard_tank", "physical", "top", "Q > W > E", ("6662", "3075", "6665", "2504", "2502", "3143")),
    "Kaisa": ("onhit_marksman", "mixed", "adc", "Q > E > W", ("3087", "3124", "3115", "3302", "3157", "3089")),
    "Kalista": ("onhit_marksman", "physical", "adc", "E > Q > W", ("3153", "3124", "3302", "3085", "3026", "6673")),
    "Karma": ("enchanter_support", "magic", "support", "Q > E > W", ("6617", "3107", "6616", "4005", "6621", "3165")),
    "Karthus": ("battlemage_roamage", "magic", "jungle", "Q > E > W", ("2503", "4645", "3089", "3118", "3135", "3157")),
    "Kassadin": ("ap_assassin", "magic", "mid", "E > Q > W", ("6657", "3003", "3118", "4645", "3089", "3157")),
    "Katarina": ("ap_assassin", "mixed", "mid", "Q > E > W", ("3146", "3100", "4645", "3089", "3157", "3135")),
    "Kayle": ("onhit_marksman", "magic", "top", "E > Q > W", ("3115", "3124", "3089", "4645", "3100", "2510")),
    "Kayn": ("ad_assassin", "physical", "jungle", "Q > W > E", ("3142", "6697", "6694", "3814", "3071", "6692")),
    "Kennen": ("burst_control_mage", "magic", "top", "Q > W > E", ("3152", "4646", "4645", "3157", "3089", "3135")),
    "Khazix": ("ad_assassin", "physical", "jungle", "Q > W > E", ("6698", "3142", "6697", "6694", "3814", "6696")),
    "Kindred": ("crit_marksman", "physical", "jungle", "Q > W > E", ("3078", "6672", "6676", "3031", "3036", "3091")),
    "Kled": ("bruiser_diver", "physical", "top", "Q > W > E", ("6698", "6692", "3071", "6610", "3053", "6333")),
    "KogMaw": ("onhit_marksman", "mixed", "adc", "W > Q > E", ("3124", "3153", "3085", "3302", "3091", "6672")),
    "Leblanc": ("ap_assassin", "magic", "mid", "W > Q > E", ("6655", "4646", "4645", "3089", "3135", "3157")),
    "LeeSin": ("bruiser_diver", "physical", "jungle", "Q > W > E", ("6692", "6610", "3071", "6333", "3053", "3026")),
    "Leona": ("engage_tank_support", "magic", "support", "W > E > Q", ("3190", "3050", "3109", "2524", "3075", "3110")),
    "Lillia": ("ap_bruiser", "magic", "jungle", "Q > E > W", ("6653", "4633", "3157", "4629", "3089", "3135")),
    "Lissandra": ("burst_control_mage", "magic", "mid", "Q > W > E", ("3118", "6655", "4645", "3157", "3089", "3137")),
    "Locke": ("ap_assassin", "magic", "mid", "Q > E > W", ("3100", "4646", "4645", "3089", "3157", "3135")),
    "Lucian": ("spell_caster_adc", "physical", "adc", "Q > E > W", ("3508", "6675", "3031", "3036", "3094", "3072")),
    "Lulu": ("enchanter_support", "magic", "support", "E > W > Q", ("6617", "3504", "3107", "6616", "6621", "3222")),
    "Lux": ("artillery_poke_mage", "magic", "mid", "E > Q > W", ("6655", "4645", "4628", "3089", "3135", "3157")),
    "Malphite": ("vanguard_tank", "magic", "top", "Q > E > W", ("3068", "3075", "3110", "6665", "2504", "6662")),
    "Malzahar": ("battlemage_roamage", "magic", "mid", "E > Q > W", ("2503", "6653", "3116", "3157", "3089", "3135")),
    "Maokai": ("engage_tank_support", "magic", "support", "Q > W > E", ("3190", "2502", "3109", "3075", "6665", "4401")),
    "MasterYi": ("onhit_duelist", "physical", "jungle", "Q > E > W", ("3153", "3124", "6672", "3091", "6333", "3026")),
    "Mel": ("burst_control_mage", "magic", "mid", "Q > E > W", ("2503", "6655", "4628", "4645", "3089", "3137")),
    "Milio": ("enchanter_support", "magic", "support", "E > W > Q", ("6620", "6617", "3107", "6621", "3504", "3222")),
    "MissFortune": ("crit_marksman", "physical", "adc", "Q > W > E", ("6676", "3031", "3036", "3072", "3094", "3142")),
    "MonkeyKing": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("3078", "6610", "3071", "6333", "3053", "3156")),
    "Mordekaiser": ("ap_bruiser", "magic", "top", "Q > E > W", ("3116", "4633", "6653", "3157", "3065", "6665")),
    "Morgana": ("mage_poke_support", "magic", "support", "W > Q > E", ("6653", "3157", "3116", "2503", "3165", "3137")),
    "Naafiri": ("ad_assassin", "physical", "mid", "Q > E > W", ("6698", "6692", "6694", "3814", "3142", "3071")),
    "Nami": ("enchanter_support", "magic", "support", "W > E > Q", ("4005", "6617", "3107", "6616", "6621", "2065")),
    "Nasus": ("juggernaut", "physical", "top", "Q > W > E", ("3078", "3110", "3065", "3053", "3742", "6665")),
    "Nautilus": ("engage_tank_support", "magic", "support", "Q > W > E", ("3190", "3050", "3109", "2524", "3075", "3110")),
    "Neeko": ("burst_control_mage", "magic", "mid", "Q > E > W", ("3152", "4646", "3157", "4645", "3089", "3137")),
    "Nidalee": ("ap_assassin", "magic", "jungle", "Q > E > W", ("3100", "4645", "3157", "3089", "3135", "3152")),
    "Nilah": ("crit_marksman", "physical", "adc", "Q > E > W", ("6676", "3031", "3036", "6673", "3072", "6333")),
    "Nocturne": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("6631", "3073", "3071", "6333", "3156", "3026")),
    "Nunu": ("vanguard_tank", "magic", "jungle", "Q > E > W", ("3068", "3742", "3065", "3075", "6665", "6653")),
    "Olaf": ("juggernaut", "physical", "top", "Q > E > W", ("6631", "6610", "6333", "3053", "3065", "3074")),
    "Orianna": ("burst_control_mage", "magic", "mid", "Q > W > E", ("2503", "3003", "6655", "4645", "3089", "3157")),
    "Ornn": ("vanguard_tank", "magic", "top", "Q > W > E", ("3068", "6664", "3075", "6665", "2504", "3110")),
    "Pantheon": ("bruiser_diver", "physical", "top", "Q > W > E", ("6692", "6610", "3071", "3053", "6333", "3814")),
    "Poppy": ("vanguard_tank", "physical", "top", "Q > E > W", ("3068", "6662", "3075", "3190", "3742", "4401")),
    "Pyke": ("ad_assassin", "physical", "support", "Q > E > W", ("3179", "3142", "3814", "6695", "6696", "3026")),
    "Qiyana": ("ad_assassin", "physical", "mid", "Q > E > W", ("6698", "3142", "6697", "6694", "3814", "6695")),
    "Quinn": ("crit_marksman", "physical", "top", "Q > W > E", ("3142", "6676", "3031", "3036", "3814", "3094")),
    "Rakan": ("engage_tank_support", "magic", "support", "W > E > Q", ("2065", "3190", "3050", "3109", "3107", "2524")),
    "Rammus": ("vanguard_tank", "magic", "jungle", "Q > W > E", ("3075", "3068", "3742", "6665", "2504", "3143")),
    "RekSai": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("6631", "3071", "3053", "6333", "3748", "3026")),
    "Rell": ("engage_tank_support", "magic", "support", "W > E > Q", ("3190", "3050", "3109", "2524", "3075", "6665")),
    "Renata": ("enchanter_support", "magic", "support", "E > Q > W", ("2065", "3190", "3107", "3222", "3110", "2524")),
    "Renekton": ("bruiser_diver", "physical", "top", "Q > E > W", ("6692", "3071", "6610", "3053", "6333", "3161")),
    "Rengar": ("ad_assassin", "physical", "jungle", "Q > E > W", ("6698", "3142", "6697", "3036", "3031", "3814")),
    "Riven": ("bruiser_diver", "physical", "top", "Q > E > W", ("6692", "6610", "3071", "6333", "3161", "3026")),
    "Rumble": ("ap_bruiser", "magic", "top", "Q > E > W", ("6653", "4645", "3157", "8010", "3089", "3135")),
    "Ryze": ("battlemage_roamage", "magic", "mid", "Q > E > W", ("6657", "3003", "4629", "3157", "3089", "3135")),
    "Samira": ("crit_marksman", "physical", "adc", "Q > E > W", ("6676", "3031", "3036", "6673", "3072", "3026")),
    "Sejuani": ("vanguard_tank", "magic", "jungle", "W > Q > E", ("3068", "3084", "3075", "2504", "6665", "3083")),
    "Senna": ("enchanter_support", "physical", "support", "Q > W > E", ("3071", "3094", "3031", "3033", "3814", "3179")),
    "Seraphine": ("enchanter_support", "magic", "support", "Q > E > W", ("6620", "6617", "6616", "3107", "2503", "3165")),
    "Sett": ("juggernaut", "physical", "top", "Q > W > E", ("6631", "2501", "3053", "3181", "3071", "3084")),
    "Shaco": ("ad_assassin", "mixed", "jungle", "Q > E > W", ("3142", "6699", "6676", "3031", "3036", "3814")),
    "Shen": ("vanguard_tank", "mixed", "top", "Q > E > W", ("3748", "6664", "3068", "3075", "2504", "3190")),
    "Shyvana": ("ap_bruiser", "mixed", "jungle", "E > Q > W", ("3161", "6653", "4633", "3115", "3748", "6665")),
    "Singed": ("ap_bruiser", "magic", "top", "Q > E > W", ("6653", "3116", "3742", "4629", "4401", "4633")),
    "Sion": ("vanguard_tank", "physical", "top", "Q > W > E", ("3068", "6664", "3084", "2502", "3075", "6665")),
    "Sivir": ("crit_marksman", "physical", "adc", "Q > W > E", ("3508", "6675", "3031", "3036", "3072", "3094")),
    "Skarner": ("vanguard_tank", "physical", "jungle", "Q > W > E", ("3084", "3068", "3075", "2502", "6665", "2504")),
    "Smolder": ("spell_caster_adc", "physical", "adc", "Q > W > E", ("3508", "3161", "3094", "3036", "3072", "3031")),
    "Sona": ("enchanter_support", "magic", "support", "Q > W > E", ("6620", "6617", "6616", "3107", "6621", "3003")),
    "Soraka": ("enchanter_support", "magic", "support", "W > Q > E", ("6617", "3107", "6621", "3222", "3083", "6616")),
    "Swain": ("battlemage_roamage", "magic", "mid", "Q > E > W", ("3118", "6653", "3116", "3157", "8010", "3065")),
    "Sylas": ("ap_bruiser", "magic", "mid", "W > Q > E", ("3152", "3100", "4645", "3157", "4629", "3089")),
    "Syndra": ("burst_control_mage", "magic", "mid", "Q > E > W", ("6655", "2503", "4645", "4646", "3089", "3135")),
    "TahmKench": ("vanguard_tank", "magic", "top", "Q > W > E", ("3084", "3068", "2502", "3065", "3075", "6665")),
    "Taliyah": ("burst_control_mage", "magic", "mid", "Q > E > W", ("2503", "4629", "4645", "3157", "3089", "3137")),
    "Talon": ("ad_assassin", "physical", "mid", "W > Q > E", ("3142", "6698", "6697", "6694", "3814", "6696")),
    "Taric": ("engage_tank_support", "magic", "support", "Q > W > E", ("3190", "3119", "3110", "3109", "3107", "3065")),
    "Teemo": ("ap_bruiser", "magic", "top", "E > Q > W", ("3115", "6653", "3118", "4645", "3089", "3135")),
    "Thresh": ("engage_tank_support", "magic", "support", "Q > E > W", ("3190", "3109", "3050", "3110", "2524", "3075")),
    "Tristana": ("crit_marksman", "physical", "adc", "E > Q > W", ("3032", "6675", "3031", "3036", "3094", "3072")),
    "Trundle": ("juggernaut", "physical", "top", "Q > W > E", ("3074", "3078", "3153", "3181", "3742", "3065")),
    "Tryndamere": ("crit_marksman", "physical", "top", "Q > E > W", ("3074", "3046", "3031", "6675", "3036", "3153")),
    "TwistedFate": ("burst_control_mage", "magic", "mid", "Q > W > E", ("6657", "3100", "3094", "3157", "3089", "3135")),
    "Twitch": ("crit_marksman", "physical", "adc", "E > Q > W", ("3032", "3085", "3031", "3036", "3072", "6676")),
    "Udyr": ("vanguard_tank", "mixed", "jungle", "R > W > E", ("6653", "3742", "4401", "6665", "3110", "3065")),
    "Urgot": ("juggernaut", "physical", "top", "W > Q > E", ("3071", "3053", "3748", "3181", "6665", "3075")),
    "Varus": ("onhit_marksman", "physical", "adc", "Q > W > E", ("3153", "3124", "3302", "3085", "3091", "3026")),
    "Vayne": ("onhit_marksman", "physical", "adc", "W > Q > E", ("3153", "3124", "3302", "3046", "6672", "6665")),
    "Veigar": ("burst_control_mage", "magic", "mid", "Q > W > E", ("6655", "3089", "3157", "3135", "3102", "4645")),
    "Velkoz": ("artillery_poke_mage", "magic", "support", "Q > W > E", ("2503", "4628", "4645", "3157", "3089", "3135")),
    "Vex": ("burst_control_mage", "magic", "mid", "Q > E > W", ("6655", "4646", "4645", "3157", "3089", "3135")),
    "Vi": ("bruiser_diver", "physical", "jungle", "Q > E > W", ("6610", "3071", "3053", "6333", "3078", "3026")),
    "Viego": ("onhit_duelist", "physical", "jungle", "Q > E > W", ("3078", "6610", "6672", "3053", "6333", "3026")),
    "Viktor": ("burst_control_mage", "magic", "mid", "E > Q > W", ("2503", "3100", "4645", "3089", "3157", "3135")),
    "Vladimir": ("battlemage_roamage", "magic", "mid", "Q > E > W", ("4629", "4633", "3089", "3157", "3135", "3152")),
    "Volibear": ("juggernaut", "mixed", "top", "W > Q > E", ("6657", "6675", "3065", "6662", "3742", "4633")),
    "Warwick": ("bruiser_diver", "mixed", "jungle", "W > Q > E", ("6631", "3153", "3748", "3065", "3742", "3053")),
    "Xayah": ("crit_marksman", "physical", "adc", "E > Q > W", ("3508", "6675", "3031", "3036", "3072", "3094")),
    "Xerath": ("artillery_poke_mage", "magic", "support", "Q > W > E", ("6655", "4628", "4645", "3089", "3135", "3102")),
    "XinZhao": ("bruiser_diver", "physical", "jungle", "W > E > Q", ("6610", "6692", "3071", "3053", "6333", "3078")),
    "Yasuo": ("onhit_duelist", "physical", "mid", "Q > E > W", ("3153", "3031", "6673", "3046", "6333", "3026")),
    "Yone": ("onhit_duelist", "physical", "mid", "Q > E > W", ("3153", "3031", "6673", "3046", "6333", "3026")),
    "Yorick": ("juggernaut", "physical", "top", "Q > E > W", ("3078", "3181", "6694", "3053", "3742", "3161")),
    "Yunara": ("crit_marksman", "physical", "adc", "Q > E > W", ("3032", "3085", "3031", "3036", "3072", "3094")),
    "Yuumi": ("enchanter_support", "magic", "support", "E > Q > W", ("6617", "3504", "6616", "6621", "3222", "3107")),
    "Zaahen": ("bruiser_diver", "physical", "top", "Q > E > W", ("3078", "6610", "3071", "3053", "6333", "3161")),
    "Zac": ("vanguard_tank", "magic", "jungle", "W > E > Q", ("3068", "3065", "3075", "6665", "4633", "3083")),
    "Zed": ("ad_assassin", "physical", "mid", "Q > E > W", ("6692", "6698", "6694", "3814", "3142", "6696")),
    "Zeri": ("crit_marksman", "physical", "adc", "Q > W > E", ("3087", "3085", "3031", "3036", "3094", "3072")),
    "Ziggs": ("artillery_poke_mage", "magic", "adc", "Q > E > W", ("6655", "4645", "4628", "3089", "3135", "3157")),
    "Zilean": ("enchanter_support", "magic", "support", "Q > E > W", ("2065", "4629", "3110", "3107", "3222", "3003")),
    "Zoe": ("burst_control_mage", "magic", "mid", "Q > E > W", ("6655", "3100", "4645", "3089", "3135", "3157")),
    "Zyra": ("mage_poke_support", "magic", "support", "E > Q > W", ("6653", "3116", "2503", "3165", "3157", "3137")),
}

CHAMPION_SUBCLASS_MAP: Dict[str, Dict[str, Any]] = {
    ckey: {
        "subclass": sc,
        "damage_type": dmg_t,
        "default_role": d_role,
        "skill_order": sk_order,
        "core_items": list(core_ids),
        "cannot_buy_boots": ckey == "Cassiopeia",
        "crit_cap_items": 2 if ckey in ("Yasuo", "Yone") else 4,
        "no_attack_speed": ckey in ("Urgot",),
        "no_crit_or_onhit_filler": ckey in ("Urgot",),
    }
    for ckey, (sc, dmg_t, d_role, sk_order, core_ids) in _RAW_173.items()
}

# Champions whose flex support pick behaves as Enchanter rather than Damage Poke Mage
_FLEX_ENCHANTER_SUPPORTS = {
    "Lulu",
    "Milio",
    "Nami",
    "Soraka",
    "Janna",
    "Sona",
    "Yuumi",
    "Renata",
    "Karma",
    "Seraphine",
    "Zilean",
    "Ivern",
    "Senna",
}

_MELEE_SUPPORT_TANKS = {
    "Leona",
    "Nautilus",
    "Thresh",
    "Blitzcrank",
    "Alistar",
    "Braum",
    "Rell",
    "Taric",
    "Rakan",
    "TahmKench",
    "Maokai",
    "Poppy",
    "Shen",
    "Galio",
    "Bard",
    "Amumu",
}

_FLEX_MAGE_SUPPORTS = {
    "Brand",
    "Zyra",
    "Velkoz",
    "Xerath",
    "Lux",
    "Morgana",
    "Swain",
    "Neeko",
    "Fiddlesticks",
    "Annie",
    "Hwei",
}


def resolve_champion_archetype(
    champion_key: Optional[str],
    role: Optional[str] = None,
    tags: Optional[List[str]] = None,
    partype: Optional[str] = None,
    off_meta: bool = False,
) -> Optional[Dict[str, Any]]:
    """
    Resolves authoritative 16-subclass metadata for a known champion, adapting
    cleanly to role flexes (e.g., Support Lux/Seraphine vs. Mid Lux).
    Returns None when champion_key is unrecognized so fallback inference remains pure.
    """
    if not champion_key:
        return None
    entry = CHAMPION_SUBCLASS_MAP.get(champion_key)
    if not entry:
        return None

    subclass = entry["subclass"]
    dmg_type = entry["damage_type"]
    core_items = list(entry["core_items"])
    resolved_role = (role or entry["default_role"]).lower()

    if resolved_role == "support" and not off_meta:
        if champion_key in _FLEX_ENCHANTER_SUPPORTS:
            subclass = "enchanter_support"
            if champion_key == "Senna":
                core_items = ["3071", "3094", "3031", "3033", "3814", "3179"]
            else:
                core_items = ["6617", "3107", "6616", "3504", "6621", "2065"]
        elif champion_key in _MELEE_SUPPORT_TANKS:
            subclass = "engage_tank_support"
            core_items = ["3190", "3109", "3050", "2524", "3075", "3110"]
        elif champion_key in _FLEX_MAGE_SUPPORTS:
            subclass = "mage_poke_support"
            core_items = ["6653", "3116", "2503", "3165", "3157", "4628"]

    return {
        "subclass": subclass,
        "subclass_label": SUBCLASS_LABELS.get(subclass, subclass),
        "damage_type": dmg_type,
        "default_role": entry["default_role"],
        "skill_order": entry["skill_order"],
        "core_items": core_items,
        "cannot_buy_boots": bool(entry["cannot_buy_boots"]),
        "crit_cap_items": int(entry["crit_cap_items"]),
        "no_attack_speed": bool(entry["no_attack_speed"]),
        "off_meta": bool(off_meta),
        "tags": list(tags or []),
        "partype": partype or "Mana",
    }


def build_lane_starter_plan(
    champion_key: str,
    profile: Dict[str, Any],
    role: str,
    game_map: str,
    patch_version: Optional[str] = None,
    match_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Builds official LoL starting item, skill max order, and mode-accurate recall guidance."""
    subclass = str(profile.get("subclass") or "")
    dmg_type = str(profile.get("damage_type") or ("magic" if profile.get("is_ap_user") and not profile.get("is_ad_user") else "physical"))
    skill_order = str(profile.get("skill_order") or "Q > E > W")
    is_aram_family = game_map in ("aram", "aram_mayhem")
    threats = set((match_context or {}).get("enemy_threats") or [])
    opp_traits = (match_context or {}).get("opponent_traits") or {}
    facing_poke = ("poke_siege" in threats) or bool(opp_traits.get("is_ranged_poke"))

    if is_aram_family:
        if subclass in ("vanguard_tank", "engage_tank_support"):
            starter_id, starter_name = "2051", "Guardian's Horn"
        elif dmg_type == "magic" or profile.get("is_ap_user"):
            starter_id, starter_name = "3112", "Guardian's Orb"
        else:
            starter_id, starter_name = "3184", "Guardian's Hammer"
    elif role == "jungle":
        if subclass in ("vanguard_tank", "juggernaut"):
            starter_id, starter_name = "1102", "Gustwalker Hatchling"
        elif subclass in ("ad_assassin", "ap_assassin", "bruiser_diver"):
            starter_id, starter_name = "1101", "Scorchclaw Pup"
        else:
            starter_id, starter_name = "1103", "Mosstomper Seedling"
    elif role == "support":
        starter_id, starter_name = "3865", "World Atlas"
    elif profile.get("is_melee") and facing_poke:
        starter_id, starter_name = "1054", "Doran's Shield"
    elif subclass in ("vanguard_tank", "juggernaut"):
        starter_id, starter_name = "1054", "Doran's Shield"
    elif dmg_type == "magic" and champion_key != "Katarina":
        starter_id, starter_name = "1056", "Doran's Ring"
    else:
        starter_id, starter_name = "1055", "Doran's Blade"

    return {
        "starter_item_id": starter_id,
        "starter_name": starter_name,
        "starter_icon_url": build_item_icon_url(patch_version, starter_id),
        "skill_order": skill_order,
    }
