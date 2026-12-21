export const studies = [
  {
    name: "PSA holdout",
    category: "Home electronics",
    title: "Should we expand the soundbar campaign?",
    question:
      "A retailer tested streaming TV against a neutral public service ad. Did enough extra households buy to fund a second flight?",
    actual: [556, 592, 571, 631, 605, 677, 648, 720],
    control: [465, 503, 472, 516, 485, 529, 500, 530],
    cost: 60000,
    value: 240,
    margin: 45,
    design:
      "Randomize eligible households 1:1 before bidding. Keep bidding and frequency rules identical. At a win, serve the product spot or a neutral public service announcement (PSA). Count each assigned household once, even if it never wins.",
    risk: "Check assignment balance, cross-device leakage and whether the PSA changes shopping behavior. The comparison is against a PSA. Spend includes both creatives’ media costs.",
    next: "Test a second flight with fresh households and keep the randomized PSA control.",
  },
  {
    name: "Ghost ads",
    category: "Beauty & personal care",
    title: "Is retargeting winning new sales?",
    question:
      "A beauty brand sees plenty of purchases after exposure. How many shoppers would have bought the serum anyway?",
    actual: [512, 545, 542, 580, 573, 617, 604, 627],
    control: [501, 522, 534, 560, 562, 592, 579, 610],
    cost: 20000,
    value: 80,
    margin: 50,
    design:
      "Randomize eligible households before bidding. Suppress campaign delivery for controls. Log would-be wins with a validated shadow auction using the same bid, pacing and frequency rules. Another ad can fill the slot. Analyze all assignments to estimate the campaign policy effect.",
    risk: "A bid request alone cannot establish a would-be win. Audit shadow wins against actual auction outcomes. This demo uses aggregate assignments and does not simulate auctions or condition on winners.",
    next: "Separate existing buyers from prospects and repeat the holdout before expanding retargeting.",
  },
  {
    name: "Geo lift",
    category: "Grocery",
    title: "Should we add more store markets?",
    question:
      "A grocer ran local CTV in eight markets. Matched markets held out so in-store sales could be measured without household matching.",
    actual: [1020, 1230, 1110, 1330, 1270, 1490, 1430, 1740],
    control: [900, 1040, 1000, 1150, 1070, 1260, 1220, 1480],
    cost: 30000,
    value: 100,
    margin: 35,
    design:
      "Match 16 comparable markets into eight pairs using historical order volume, trends and store footprint. Randomly assign one in each pair to CTV. Count all store orders during the same four weeks. Each point is a pair, sorted by control volume.",
    risk: "Check border spillover, stockouts and local promotions. Eight independent pairs give limited precision. Confirm the result with a larger randomized rollout or assignment-based inference.",
    next: "Randomize the next set of matched store markets and monitor cross-border shopping.",
  },
  {
    name: "Difference-in-differences",
    category: "Sporting goods",
    title: "Did streaming TV beat the seasonal upswing?",
    question:
      "A running shoe launch coincided with a seasonal surge. A comparison region helps separate the campaign from the broader trend.",
    actual: [900, 950, 930, 1020, 1190, 1260, 1240, 1410],
    control: [700, 750, 730, 820, 890, 930, 950, 1030],
    cost: 15000,
    value: 130,
    margin: 45,
    design:
      "CTV starts in week 5 in one region. The comparison region remains untreated. Estimate the average pre-period gap, then add it to each comparison week to predict untreated sales. Sum the four post-launch gaps against that prediction.",
    risk: "The identifying assumption is parallel trends in the absence of CTV. Pre-period alignment cannot prove it. Check promotions, stock and spillover. Two regions cannot support credible cluster-based uncertainty here.",
    next: "Validate the estimate in a randomized multi-market test before committing more budget.",
  },
];
export const sum = (a) => a.reduce((s, v) => s + v, 0);
export function analyze(i, spend, value, margin, share, retention) {
  const { actual, control } = studies[i],
    start = i === 3 ? 4 : 0;
  const gap = start
    ? (sum(actual.slice(0, start)) - sum(control.slice(0, start))) / start
    : 0;
  const baseline = control.map((x) => x + gap);
  const a = sum(actual.slice(start)),
    b = sum(baseline.slice(start)),
    effect = a - b;
  let radius = null;
  if (i < 2) {
    // Independent treatment and control arms with 200,000 households each
    radius = 1.96 * Math.sqrt(a * (1 - a / 200000) + b * (1 - b / 200000));
  } else if (i === 2) {
    const ss = sum(actual.map((v, k) => (v - control[k] - effect / 8) ** 2));
    radius = 2.364624 * Math.sqrt((8 * ss) / 7);
  }
  const revenue = effect * value,
    rate = margin / 100,
    profit = revenue * rate - spend;
  const low = radius === null ? null : (effect - radius) * value * rate - spend;
  const high =
    radius === null ? null : (effect + radius) * value * rate - spend;
  const marginal = ((revenue / spend) * retention) / 100;
  const eligible = low !== null && low > 0 && marginal * rate > 1;
  const budget = eligible ? Math.floor((profit * share) / 100) : 0;
  return {
    baseline,
    a,
    b,
    effect,
    radius,
    revenue,
    profit,
    low,
    high,
    marginal,
    budget,
    forecast: budget * (marginal * rate - 1),
    status: eligible
      ? "Reinvest"
      : high !== null && high < 0
        ? "Reallocate"
        : "Hold",
  };
}
