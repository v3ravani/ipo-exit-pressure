export interface OverviewKPIs {
  universe_screened: number;
  featured_companies: number;
  observation_period: string;
  median_listing_gain_pct: number;
  mean_listing_gain_pct: number;
  median_bhar_30_pct: number;
  median_bhar_90_pct: number;
  positive_aftermarket_90d: number;
  negative_aftermarket_90d: number;
  dataset_completeness_pct: number;
}

export interface OverviewResponse {
  kpis: OverviewKPIs;
  listing_distribution: Array<{
    symbol: string;
    display_name: string;
    sector: string;
    listing_gain_pct: number;
    listing_open_to_close_pct: number;
    issue_size_cr: number;
  }>;
  cumulative_trajectories: Array<{
    session_idx: number;
    median_stock_idx: number;
    mean_stock_idx: number;
    median_mkt_idx: number;
    median_bhar_pct: number;
    mean_q_sebi: number;
    median_abn_to: number;
    active_ipos: number;
  }>;
  sector_comparison: Array<{
    sector: string;
    count: number;
    median_lg_pct: number;
    median_bhar30_pct: number;
    median_bhar90_pct: number;
    median_bhar180_pct: number;
  }>;
  listing_vs_aftermarket: Array<{
    symbol: string;
    display_name: string;
    sector: string;
    listing_gain_pct: number;
    bhar_30_mkt_pct: number;
    bhar_90_mkt_pct: number;
    bhar_180_mkt_pct: number | null;
    retail_x: number | null;
    issue_size_cr: number;
    w1_abnormal_turnover: number;
  }>;
  pressure_profile: Array<{
    session_idx: number;
    mean_q_sebi: number;
    median_abn_to: number;
    active_ipos: number;
  }>;
}

export interface UniverseCompany {
  isin: string;
  symbol: string;
  display_name: string;
  sector: string;
  sector_index: string;
  listing_date: string;
  listing_year: number;
  icdr_regulation: string;
  issue_price: number;
  issue_size_cr: number;
  fresh_issue_cr: number;
  ofs_issue_cr: number;
  qib_x: number | null;
  nii_x: number | null;
  retail_x: number | null;
  total_x: number | null;
  listing_gain_pct: number;
  listing_open_to_close_pct: number;
  ret_5_pct: number | null;
  ret_30_pct: number | null;
  ret_90_pct: number | null;
  ret_180_pct: number | null;
  ret_252_pct: number | null;
  bhar_30_mkt_pct: number | null;
  bhar_90_mkt_pct: number | null;
  bhar_180_mkt_pct: number | null;
  latest_post_listing_return_pct: number;
  latest_issue_to_date_return_pct: number;
  max_drawdown_pct: number;
  observed_sessions: number;
  completeness_pct: number | null;
  logo_url: string | null;
  logo_status: string;
}

export interface DailySeriesRow {
  session_idx: number;
  trade_date: string;
  open_raw: number;
  high_raw: number;
  low_raw: number;
  close_raw: number;
  close_adj: number;
  traded_qty: number;
  turnover_cr: number;
  no_of_trades: number | null;
  delivery_qty: number | null;
  delivery_pct: number | null;
  daily_return_pct: number | null;
  ar_mkt_pct: number | null;
  car_mkt_pct: number;
  bhar_mkt_pct: number;
  stock_idx_100: number;
  mkt_idx_100: number;
  sector_idx_100: number;
  rolling_vol_20d_pct: number | null;
  drawdown_pct: number;
  amihud_illiq: number | null;
  turnover_to_float: number;
  abnormal_turnover: number;
  q_sebi_calibrated: number;
  q_signed_deliv_shock: number | null;
  is_anchor_unlock_30d: boolean;
  is_anchor_unlock_90d: boolean;
}

export interface SimulationTrajectoryPoint {
  session_idx: number;
  trade_date: string;
  observed_price: number;
  baseline_model_price: number;
  counterfactual_price: number;
  ci_low_90: number;
  ci_high_90: number;
  q_base: number;
  q_cf: number;
  price_diff_inr: number;
  reduced_50pct_price: number;
  increased_50pct_price: number;
}

export interface SimulationResponse {
  run_id: string;
  symbol: string;
  display_name: string;
  isin: string;
  dataset_version: string;
  model_version: string;
  spec_name: string;
  effective_horizon: number;
  parameters: {
    symbol: string;
    horizon_sessions: number;
    pressure_multiplier: number;
    pressure_duration_sessions: number;
    liquidity_sensitivity_mult: number;
    model_spec: string;
    n_bootstrap: number;
  };
  explainability: {
    equation: string;
    estimated_params: Record<string, number>;
    disclaimer: string;
  };
  scenario_table: Array<{
    scenario: string;
    assumed_pressure_mult: number;
    terminal_price: number;
    diff_from_observed_inr: number;
    diff_pct: number;
    ci_low_90: number;
    ci_high_90: number;
  }>;
  series: SimulationTrajectoryPoint[];
}
