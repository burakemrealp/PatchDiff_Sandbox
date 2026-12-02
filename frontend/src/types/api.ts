export interface HealthResponse {
  status: string;
  services: {
    postgresql: string;
    redis: string;
  };
  active_llm_provider: string;
}

export interface ChampionSummary {
  key: string;
  name: string;
  title: string;
  patch_version: string;
  base_stats: Record<string, number>;
  icon_url?: string | null;
  splash_url?: string | null;
}

export interface ItemSummary {
  item_id: string;
  name: string;
  gold_total: number;
  stats: Record<string, number>;
  icon_url?: string | null;
}

export interface StatDelta {
  stat_name: string;
  stat_label?: string | null;
  old_value: number;
  new_value: number;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
  delta_percent: number;
}

export interface ScalingDelta {
  scaling_stat: string;
  old_ratio: number;
  new_ratio: number;
}

export interface AbilityDelta {
  slot: 'P' | 'Q' | 'W' | 'E' | 'R';
  ability_name?: string | null;
  damage_type: 'physical' | 'magic' | 'true';
  old_base_damage?: number[] | null;
  new_base_damage?: number[] | null;
  old_cooldown?: number[] | null;
  new_cooldown?: number[] | null;
  old_mana_cost?: number[] | null;
  new_mana_cost?: number[] | null;
  scaling_changes: ScalingDelta[];
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
}

export interface MechanicDelta {
  spell_name: string;
  spell_label?: string | null;
  field_name: string;
  field_label?: string | null;
  old_values: number[];
  new_values: number[];
  display_old?: string | null;
  display_new?: string | null;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
}

export interface ChampionPatchDiff {
  champion_key: string;
  summary?: string | null;
  stat_deltas: StatDelta[];
  ability_deltas: AbilityDelta[];
  mechanic_deltas?: MechanicDelta[];
}

export interface PatchPayload {
  patch_version: string;
  champions: ChampionPatchDiff[];
}

export interface ParsePatchResponse {
  patch_version: string;
  engine_used: string;
  latency_ms: number;
  payload: PatchPayload;
  sanity_warnings: string[];
}

export interface LevelCurvePoint {
  level: number;
  target_hp: number;
  old_burst: number;
  new_burst: number;
  burst_delta_pct: number;
  old_dps: number;
  new_dps: number;
  dps_delta_pct: number;
  old_ttk_sec: number;
  new_ttk_sec: number;
  ttk_diff_sec: number;
  ehp_delta_pct: number;
  magic_ehp_delta_pct?: number;
}

export interface SimulationResult {
  champion_key: string;
  target_profile: 'squishy' | 'bruiser' | 'tank';
  target_label: string;
  game_context?: GameContext;
  summary: {
    early_game_lvl6: LevelCurvePoint;
    mid_game_lvl11: LevelCurvePoint;
    late_game_lvl18: LevelCurvePoint;
    late_game_lvl20?: LevelCurvePoint;
    avg_burst_delta_pct: number;
    avg_dps_delta_pct: number;
    avg_ehp_delta_pct: number;
    avg_magic_ehp_delta_pct?: number;
  };
  abilities: Record<
    string,
    {
      name: string;
      old_net_damage: number[];
      new_net_damage: number[];
      delta_percent: number[];
      old_cooldown: number[];
      new_cooldown: number[];
    }
  >;
  level_curves: LevelCurvePoint[];
}

export interface SimulateResponse {
  cached: boolean;
  cache_key: string;
  result: SimulationResult;
}

export type RoleKey = 'top' | 'jungle' | 'mid' | 'adc' | 'support';
export type MapKey = 'sr' | 'aram' | 'aram_mayhem' | 'swiftplay';
export type GameStateKey = 'behind' | 'even' | 'ahead';
export type TeamDamageProfileKey = 'balanced' | 'full_ad' | 'full_ap';
export type TeamFrontlineKey = 'standard' | 'none' | 'strong_enchanter';
export type MacroStrategyKey = 'standard' | 'splitpush' | 'teamfight';
export type SummonerSpellKey =
  | 'auto'
  | 'flash_ignite'
  | 'flash_tp'
  | 'flash_ghost'
  | 'flash_cleanse'
  | 'flash_barrier'
  | 'flash_exhaust';

export interface SeasonPhysicsInfo {
  season_number: number;
  display_season: number;
  patch_version?: string | null;
  base_crit_damage_multiplier: number;
  attack_speed_cap: number;
  lethality_flat_ratio: number;
  ms_soft_cap_1: number;
  ms_soft_cap_2: number;
  tenacity_floor_sec: number;
  role_quests_available: boolean;
  tier3_boots_available: boolean;
  auto_adapted: boolean;
}

export interface ItemCoachTip {
  when_to_buy: string;
  how_to_use: string;
  mistake_to_avoid: string;
}

export interface TacticalPhaseItem {
  item_id: string;
  name: string;
  gold_total: number;
  icon_url?: string | null;
  is_boot?: boolean;
  reason_key?: string;
}

export interface TacticalPhaseNode {
  phase_key: 'lane_start' | 'first_recall' | 'two_item_core' | 'late_breakpoints';
  time_window: string;
  title: string;
  items: TacticalPhaseItem[];
  sit_on_component?: TacticalPhaseItem | null;
  highlight_rune?: RunePageEntry | null;
  breakpoint_stat?: string;
  breakpoint_value?: number;
  tactical_rule: string;
}

export interface MatchupSurvivalSummary {
  opponent_key: string;
  opponent_name: string;
  opponent_damage_type: string;
  opponent_is_ranged_poke: boolean;
  opponent_is_allin_burst: boolean;
  enemy_lvl6_combo: number;
  my_lvl6_hp: number;
  enemy_lvl11_combo: number;
  my_lvl11_hp: number;
  survival_margin_lvl6: number;
  survival_verdict: 'SAFE' | 'CAUTION' | 'LETHAL_RISK';
  survival_verdict_label?: string;
  lane_rule: string;
}

export interface CoachBlueprint {
  active_parameters_count: number;
  auto_parameters: string[];
  match_context: {
    opponent_champion_key?: string | null;
    opponent_name?: string | null;
    team_damage_profile: TeamDamageProfileKey;
    team_frontline: TeamFrontlineKey;
    macro_strategy: MacroStrategyKey;
    enemy_threats: string[];
    summoner_spell: SummonerSpellKey;
  };
  matchup_analysis?: MatchupSurvivalSummary | null;
  penetration_breakpoint?: {
    stat: string;
    threshold: number;
    note: string;
  };
  phases: TacticalPhaseNode[];
  item_coach_cards?: Record<string, ItemCoachTip>;
}

export interface LaneStarterPlan {
  starter_item_id: string;
  starter_name: string;
  starter_icon_url?: string | null;
  skill_order: string;
}

export interface MayhemAugmentSlot {
  slot_index: number;
  unlock_level: number;
  augment_id: number;
  api_name: string;
  rarity: 'Prismatic' | 'Gold' | 'Silver';
  name: string;
  icon_url?: string | null;
  reason: string;
}

export interface MayhemAugmentsPlan {
  mode: string;
  runes_disabled: boolean;
  exhaust_disabled: boolean;
  rules_note: string;
  slots: MayhemAugmentSlot[];
}

export interface AramModifiers {
  champion_key: string;
  dmg_dealt: number;
  dmg_taken: number;
  healing: number;
  shielding: number;
  ability_haste: number;
  total_as: number;
  tenacity: number;
  energyregen_mod: number;
  has_modifiers: boolean;
}

export interface GameContext {
  role: RoleKey;
  role_label: string;
  game_map: MapKey;
  map_label: string;
  role_quests_enabled: boolean;
  runes_enabled?: boolean;
  quest_reward: string;
  max_level: number;
  legendary_slots: number;
  separate_boot_slot: boolean;
  total_item_slots: number;
  tier3_boots: boolean;
  aram_modifiers?: AramModifiers | null;
  season_physics?: SeasonPhysicsInfo | null;
}

export interface LatestPatchInfo {
  version: string;
  display_version?: string | null;
  previous_version: string | null;
  previous_display_version?: string | null;
  sync_status: string;
  champions_count: number;
  items_count: number;
  runes_count: number;
  champions_changed: number;
  items_changed: number;
  runes_changed?: number;
  synced_at: string | null;
}

export interface LatestPatchResponse {
  synced: boolean;
  is_syncing: boolean;
  patch: LatestPatchInfo | null;
}

export interface SyncPatchResponse {
  status: 'up_to_date' | 'synced' | 'already_running' | 'error';
  message?: string;
  latest_version?: string;
  previous_version?: string | null;
  champions_count?: number;
  items_count?: number;
  runes_count?: number;
  champions_changed?: number;
  items_changed?: number;
}

export interface AutoChampionDiffEntry {
  entity_key: string;
  entity_name: string;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
  icon_url?: string | null;
  splash_url?: string | null;
  diff: ChampionPatchDiff;
}

export interface AutoItemDiffEntry {
  entity_key: string;
  entity_name: string;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
  icon_url?: string | null;
  diff: {
    item_id: string;
    name: string;
    gold_change: { old_gold: number; new_gold: number; delta: number; direction: string } | null;
    stat_changes: {
      stat_name: string;
      old_value: number;
      new_value: number;
      delta_percent: number;
      direction: string;
    }[];
    direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
    summary: string;
  };
}

export interface AutoRuneDiffEntry {
  entity_key: string;
  entity_name: string;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
  icon_url?: string | null;
  diff: {
    rune_id: number;
    key: string;
    name: string;
    tree_name: string;
    summary: string;
  };
}

export interface PatchDiffsResponse {
  from_version: string | null;
  from_display_version?: string | null;
  to_version: string;
  to_display_version?: string | null;
  champions_count: number;
  items_count: number;
  runes_count?: number;
  champions: AutoChampionDiffEntry[];
  items: AutoItemDiffEntry[];
  runes?: AutoRuneDiffEntry[];
}

export interface RunePageEntry {
  rune_id: number;
  key: string;
  name: string;
  slot_index?: number;
  icon_url?: string | null;
}

export interface FullRunePage {
  primary_tree: {
    key: string;
    name: string;
    icon_url?: string | null;
    keystone: RunePageEntry;
    runes: RunePageEntry[];
  };
  secondary_tree: {
    key: string;
    name: string;
    icon_url?: string | null;
    runes: RunePageEntry[];
  };
  stat_shards: {
    slot: string;
    key: string;
    label: string;
    icon_url?: string | null;
  }[];
  synergy_notes: string[];
  stat_bonuses: Record<string, number>;
}

export interface RecommendedVariation {
  rank: number;
  playstyle: 'burst' | 'dps' | 'balanced';
  playstyle_label: string;
  score: number;
  total_gold: number;
  item_count?: number;
  items: {
    item_id: string;
    name: string;
    gold_total: number;
    stats: Record<string, number>;
    icon_url?: string | null;
    buy_order?: number;
    is_boot?: boolean;
    slot_type?: 'legendary' | 'standard_boot' | 'tier3_boot' | 'role_quest_boot';
    coach_tip?: ItemCoachTip | null;
  }[];
  keystone: {
    key: string;
    label: string;
    tree: string;
    icon_url?: string | null;
  };
  rune_page?: FullRunePage | null;
  mayhem_augments?: MayhemAugmentsPlan | null;
  metrics: {
    lvl11_burst: number;
    lvl18_burst: number;
    lvl_max_burst?: number;
    lvl11_dps: number;
    lvl18_dps: number;
    lvl_max_dps?: number;
    lvl11_ttk_sec: number;
    lvl18_ttk_sec: number;
    max_level?: number;
    phys_ehp_lvl11: number;
    magic_ehp_lvl11: number;
    ability_haste: number;
    gold_efficiency_index: number;
  };
  patch_shift: {
    from_version: string;
    to_version: string;
    lvl18_burst_delta_pct: number;
    lvl18_dps_delta_pct: number;
    lvl18_ttk_diff_sec: number;
    gold_delta: number;
    avg_power_shift_pct: number;
    status: 'GAINED' | 'LOST' | 'STABLE';
  };
  vs_old_meta: {
    burst_diff_pct: number;
    dps_diff_pct: number;
    ttk_diff_sec: number;
    gold_diff: number;
    is_new_meta_discovery: boolean;
  } | null;
  ai_review?: {
    playstyle: string;
    practicality_score: number;
    verdict: 'RECOMMENDED' | 'SITUATIONAL' | 'RISKY';
    title: string;
    rationale: string;
    rune_item_synergy?: string;
    strengths: string[];
    watchouts: string[];
  } | null;
}

export type TrapCodeKey =
  | 'STACKING_SNOWBALL_TRAP'
  | 'LUXURY_GOLD_WALL_TRAP'
  | 'FLAT_PEN_EXECUTION_TRAP';

export interface ComebackAlternativeItem {
  item_id: string;
  name: string;
  gold_total: number;
  icon_url?: string | null;
  gold_saved: number;
}

export interface WinrateTrapWarning {
  item_id: string;
  item_name: string;
  gold_total: number;
  icon_url?: string | null;
  trap_code: TrapCodeKey;
  risk_level: 'HIGH' | 'MODERATE';
  risk_label?: string;
  trap_title: string;
  trap_reason: string;
  comeback_alternative: ComebackAlternativeItem | null;
}

export interface PivotSwappedItem {
  item_id: string;
  name: string;
  gold_total: number;
  icon_url?: string | null;
}

export interface PivotStateNode {
  game_state: GameStateKey;
  state_label: string;
  tactical_rule: string;
  items: {
    item_id: string;
    name: string;
    gold_total: number;
    stats: Record<string, number>;
    icon_url?: string | null;
    buy_order?: number;
    is_boot?: boolean;
    slot_type?: 'legendary' | 'standard_boot' | 'tier3_boot' | 'role_quest_boot';
    coach_tip?: ItemCoachTip | null;
  }[];
  keystone_key: string;
  total_gold: number;
  gold_diff_vs_even: number;
  lvl11_burst: number;
  lvl18_burst: number;
  lvl11_dps: number;
  lvl18_dps: number;
  avg_ehp_lvl11: number;
  swapped_in_items: PivotSwappedItem[];
}

export interface PivotTreeReport {
  active_game_state: GameStateKey;
  active_state_label: string;
  strategy_summary: string;
  winrate_trap_warnings?: WinrateTrapWarning[];
  pivots: Record<GameStateKey, PivotStateNode>;
}

export interface RecommendBuildsReport {
  champion_key: string;
  champion_name: string;
  champion_icon_url?: string | null;
  champion_splash_url?: string | null;
  from_version: string;
  from_display_version?: string | null;
  to_version: string;
  to_display_version?: string | null;
  target_profile: 'squishy' | 'bruiser' | 'tank';
  game_state?: GameStateKey;
  game_context?: GameContext;
  coach_blueprint?: CoachBlueprint | null;
  lane_plan?: LaneStarterPlan | null;
  aram_modifiers?: AramModifiers | null;
  profile?: {
    kit_archetype_label?: string;
    patch_signals?: {
      adaptation_notes?: string[];
    };
  };
  champion_changed_in_patch: boolean;
  ai_summary?: string;
  old_meta_baseline: {
    playstyle: string;
    items: { item_id: string; name: string; gold_total: number; icon_url?: string | null }[];
    keystone: { key: string; label: string; tree: string };
    total_gold: number;
  } | null;
  winrate_trap_warnings?: WinrateTrapWarning[];
  pivot_tree?: PivotTreeReport | null;
  variations: RecommendedVariation[];
}

export interface WaveclearSpellEntry {
  slot: 'Q' | 'W' | 'E';
  name: string;
  base_damage: number;
  raw_damage: number;
  cooldown: number;
  scaling: Record<string, number>;
}

export interface WaveclearBreakpointRow {
  minute: number;
  champion_level: number;
  caster_hp: number;
  melee_hp: number;
  cannon_hp: number;
  primary_slot: 'Q' | 'W' | 'E';
  primary_spell_name: string;
  spell_damage: number;
  item_proc_damage: number;
  total_hit_damage: number;
  can_oneshot_caster: boolean;
  damage_margin: number;
  scaling_stat: string | null;
  scaling_stat_label?: string;
  current_stat_value: number;
  required_stat_value: number | null;
  missing_stat_value: number;
  full_wave_clear_sec: number;
  spells: Record<string, WaveclearSpellEntry>;
}

export interface ObjectiveBenchmarkRow {
  monster_key: 'dragon' | 'turret_overgrowth' | 'baron' | 'atakhan';
  monster_name: string;
  reference_level: number;
  monster_hp: number;
  armor: number;
  mr: number;
  sustained_dps: number;
  solo_kill_time_sec: number;
  speed_tier: 'FAST' | 'MODERATE' | 'SLOW';
  speed_label: string;
}

export interface PvELabReport {
  champion_key: string;
  champion_name: string;
  game_context?: GameContext;
  aram_modifiers?: AramModifiers | null;
  waveclear_breakpoints: WaveclearBreakpointRow[];
  objective_benchmarks: ObjectiveBenchmarkRow[];
  items: {
    item_id: string;
    name: string;
    gold_total: number;
    icon_url?: string | null;
  }[];
}

export interface PvELabResponse {
  cached: boolean;
  cache_key: string;
  report: PvELabReport;
}

export interface RecommendBuildsResponse {
  cached: boolean;
  cache_key: string;
  engine_used: string;
  latency_ms: number;
  report: RecommendBuildsReport;
}

export interface FeedbackSubmitPayload {
  patch_version: string;
  champion_key: string;
  role: string;
  game_map: string;
  target_profile: string;
  playstyle: string;
  items: { item_id: string; name: string; buy_order?: number }[];
  rune_page?: FullRunePage | null;
  rating: number;
  is_helpful: boolean;
  comment?: string;
}

export interface FeedbackCreateResponse {
  id: number;
  status: string;
  rating: number;
  is_helpful: boolean;
  created_at: string;
}

export interface FeedbackSummaryResponse {
  total_count: number;
  avg_rating: number;
  helpful_rate_pct: number;
  by_playstyle: Record<
    string,
    { count: number; avg_rating: number; helpful_rate_pct: number }
  >;
  recent_comments: {
    id: number;
    champion_key: string;
    playstyle: string;
    rating: number;
    is_helpful: boolean;
    comment: string;
    created_at: string;
  }[];
}

export type ZeroDayVerdictCode =
  | 'MODE_SPECIFIC_TRAP'
  | 'TRAP_BUFF_NET_NERF'
  | 'HIDDEN_NET_BUFF'
  | 'PLACEBO_BUFF'
  | 'PAPER_TIGER_NERF'
  | 'CONFIRMED_POWER_SPIKE'
  | 'CONFIRMED_HEAVY_NERF'
  | 'VERIFIED_BUFF'
  | 'VERIFIED_NERF'
  | 'NEUTRAL_ADJUSTMENT';

export interface ZeroDayCatalyst {
  entity_type: 'item' | 'rune';
  entity_key: string;
  entity_name: string;
  icon_url?: string | null;
  direction: 'BUFF' | 'NERF' | 'ADJUSTMENT';
}

export interface ZeroDayCoreItem {
  item_id: string;
  name: string;
  gold_total: number;
  icon_url?: string | null;
  is_boot: boolean;
}

export interface ZeroDayChampionEntry {
  champion_key: string;
  champion_name: string;
  champion_icon_url?: string | null;
  champion_splash_url?: string | null;
  role: RoleKey;
  role_label: string;
  kit_archetype_label: string;
  keystone_key: string;
  champion_changed_in_patch: boolean;
  official_direction?: 'BUFF' | 'NERF' | 'ADJUSTMENT' | null;
  power_shift_score: number;
  burst_delta_pct: number;
  dps_delta_pct: number;
  ehp_delta_pct: number;
  core_gold_delta: number;
  ecosystem_shift_pct: number;
  mechanic_shift_pct: number;
  catalysts: ZeroDayCatalyst[];
  core_items: ZeroDayCoreItem[];
  verdict_code?: ZeroDayVerdictCode;
  verdict_label?: string;
  is_myth_busted?: boolean;
  verdict_summary?: string;
}

export interface ZeroDayShareCard {
  headline: string;
  subtitle: string;
  patch_transition: string;
  champions_scanned: number;
  hidden_winners_count: number;
  hidden_losers_count: number;
  myths_busted_count: number;
  top_winner: ZeroDayChampionEntry | null;
  top_hidden_mover: ZeroDayChampionEntry | null;
  top_myth: ZeroDayChampionEntry | null;
}

export interface ZeroDayRadarReport {
  from_version: string;
  from_display_version: string;
  to_version: string;
  to_display_version: string;
  game_map: MapKey;
  map_label: string;
  target_profile: 'squishy' | 'bruiser' | 'tank';
  target_label: string;
  champions_scanned: number;
  scan_duration_ms: number;
  summary_counts: {
    hidden_winners: number;
    hidden_losers: number;
    mythbusters_total: number;
    myths_busted: number;
    items_changed: number;
    runes_changed: number;
  };
  hidden_winners: ZeroDayChampionEntry[];
  hidden_losers: ZeroDayChampionEntry[];
  mythbusters: ZeroDayChampionEntry[];
  top_winners: ZeroDayChampionEntry[];
  top_losers: ZeroDayChampionEntry[];
  share_card: ZeroDayShareCard;
}

export interface ZeroDayRadarResponse {
  cached: boolean;
  cache_key: string;
  latency_ms: number;
  radar: ZeroDayRadarReport;
}