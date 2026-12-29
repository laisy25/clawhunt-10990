/* Pure arithmetic for the Incrementality Desk reference. */
(function (global) {
  "use strict";

  const DATA = global.AD_DATA;
  const META = DATA.meta;
  const MARGIN = META.gross_margin;
  const MARKETS = META.markets.map((m) => m.code);
  const CHANNELS = META.channels.map((c) => c.code);
  const FX = {};
  DATA.fx.forEach((row) => {
    FX[row.date + "|" + row.currency] = row.local_per_usd;
  });

  const MARKET_LABELS = {};
  META.markets.forEach((m) => {
    MARKET_LABELS[m.code] = m.label;
  });
  const CHANNEL_LABELS = {};
  META.channels.forEach((c) => {
    CHANNEL_LABELS[c.code] = c.label;
  });

  function clamp(value, low, high) {
    return Math.min(high, Math.max(low, value));
  }

  /**
   * Factor implied by one completed geo-lift test.
   *
   * incremental business revenue = (treatment revenue per capita -
   * control revenue per capita) * treatment population
   * factor = incremental business revenue / treatment platform revenue
   */
  function testFactor(test) {
    const tPop = Number(test.treatment_population);
    const cPop = Number(test.control_population);
    if (!(tPop > 0) || !(cPop > 0)) {
      throw new Error("Lift test populations must be positive");
    }
    const treatmentPc = Number(test.treatment_business_revenue_usd) / tPop;
    const controlPc = Number(test.control_business_revenue_usd) / cPop;
    const incremental = (treatmentPc - controlPc) * tPop;
    const platform = Number(test.treatment_platform_revenue_usd);
    if (!(platform > 0)) {
      throw new Error("Lift test platform revenue must be positive");
    }
    return incremental / platform;
  }

  function latestTestsAsOf(cutoff) {
    const chosen = {};
    const endDates = [];
    DATA.liftTests.forEach((test) => {
      if (test.end_date > cutoff) {
        return;
      }
      endDates.push(test.end_date);
      const key = test.market + "|" + test.channel;
      if (!chosen[key] || test.end_date > chosen[key].end_date) {
        chosen[key] = test;
      }
    });
    let latest = null;
    Object.keys(chosen).forEach((key) => {
      const test = chosen[key];
      if (!latest || test.end_date > latest.end_date) {
        latest = test;
      }
    });
    return { cells: chosen, latest: latest, endDates: endDates };
  }

  function factorMap(cutoff) {
    const latest = latestTestsAsOf(cutoff);
    const cells = {};
    MARKETS.forEach((market) => {
      CHANNELS.forEach((channel) => {
        const key = market + "|" + channel;
        const test = latest.cells[key];
        if (test) {
          cells[key] = {
            factor: testFactor(test),
            source: "exact",
            round: test.round,
            test_id: test.test_id,
            end_date: test.end_date,
          };
          return;
        }
        const weighted = [];
        MARKETS.forEach((other) => {
          if (other === market) {
            return;
          }
          const otherTest = latest.cells[other + "|" + channel];
          if (!otherTest) {
            return;
          }
          weighted.push({
            factor: testFactor(otherTest),
            weight: Number(otherTest.treatment_spend_usd),
          });
        });
        if (weighted.length) {
          const totalWeight = weighted.reduce((sum, row) => sum + row.weight, 0);
          const factor = weighted.reduce((sum, row) => sum + row.factor * row.weight, 0) / totalWeight;
          cells[key] = {
            factor: factor,
            source: "proxy",
            round: "",
            test_id: "",
            end_date: latest.latest ? latest.latest.end_date : "",
          };
          return;
        }
        cells[key] = {
          factor: null,
          source: "uncalibrated",
          round: "",
          test_id: "",
          end_date: "",
        };
      });
    });
    return { cells: cells, latest: latest.latest, cutoff: cutoff };
  }

  function baseEmptyAggregate() {
    return {
      spend: 0,
      platform: 0,
      incremental: 0,
      incrementalProfit: 0,
      rows: 0,
    };
  }

  /**
   * Summarize the review for a date range and optional market/channel/search.
   * Factors always use completed tests on or before the selected end date.
   */
  function summarize(options) {
    const start = options.start;
    const end = options.end;
    const marketFilter = options.market || "";
    const channelFilter = options.channel || "";
    const search = String(options.search || "").trim().toLowerCase();
    const factors = factorMap(end);
    const daily = {};
    const byChannel = {};
    const byMarket = {};
    const cells = {};
    const campaigns = {};
    const rows = [];
    const selectedCellKeys = {};
    let spend = 0;
    let platform = 0;
    let incremental = 0;

    CHANNELS.forEach((ch) => {
      byChannel[ch] = baseEmptyAggregate();
    });
    MARKETS.forEach((m) => {
      byMarket[m] = baseEmptyAggregate();
    });

    DATA.facts.forEach((fact) => {
      if (fact.date < start || fact.date > end) {
        return;
      }
      if (marketFilter && fact.market !== marketFilter) {
        return;
      }
      if (channelFilter && fact.channel !== channelFilter) {
        return;
      }
      if (search && fact.campaign_id.toLowerCase().indexOf(search) === -1) {
        return;
      }
      const rate = FX[fact.date + "|" + fact.currency];
      if (!(rate > 0)) {
        throw new Error("Missing FX rate for " + fact.date + " " + fact.currency);
      }
      const spendUsd = Number(fact.spend_local) / rate;
      const platformUsd = Number(fact.platform_revenue_local) / rate;
      const cellKey = fact.market + "|" + fact.channel;
      const cellFactor = factors.cells[cellKey];
      const factor = cellFactor ? cellFactor.factor : null;
      const incrementalUsd = factor === null ? 0 : platformUsd * factor;
      const incrementalProfitUsd = incrementalUsd * MARGIN - spendUsd;
      spend += spendUsd;
      platform += platformUsd;
      incremental += incrementalUsd;
      selectedCellKeys[cellKey] = true;

      if (!daily[fact.date]) {
        daily[fact.date] = baseEmptyAggregate();
      }
      daily[fact.date].spend += spendUsd;
      daily[fact.date].platform += platformUsd;
      daily[fact.date].incremental += incrementalUsd;
      daily[fact.date].incrementalProfit += incrementalProfitUsd;
      daily[fact.date].rows += 1;

      byChannel[fact.channel].spend += spendUsd;
      byChannel[fact.channel].platform += platformUsd;
      byChannel[fact.channel].incremental += incrementalUsd;
      byChannel[fact.channel].incrementalProfit += incrementalProfitUsd;
      byChannel[fact.channel].rows += 1;

      byMarket[fact.market].spend += spendUsd;
      byMarket[fact.market].platform += platformUsd;
      byMarket[fact.market].incremental += incrementalUsd;
      byMarket[fact.market].incrementalProfit += incrementalProfitUsd;
      byMarket[fact.market].rows += 1;

      if (!cells[cellKey]) {
        cells[cellKey] = baseEmptyAggregate();
      }
      cells[cellKey].spend += spendUsd;
      cells[cellKey].platform += platformUsd;
      cells[cellKey].incremental += incrementalUsd;
      cells[cellKey].incrementalProfit += incrementalProfitUsd;
      cells[cellKey].rows += 1;

      if (!campaigns[fact.campaign_id]) {
        campaigns[fact.campaign_id] = {
          campaign_id: fact.campaign_id,
          market: fact.market,
          channel: fact.channel,
          spend: 0,
          platform: 0,
          incremental: 0,
        };
      }
      const campaign = campaigns[fact.campaign_id];
      campaign.spend += spendUsd;
      campaign.platform += platformUsd;
      campaign.incremental += incrementalUsd;

      rows.push({
        date: fact.date,
        market: fact.market,
        channel: fact.channel,
        campaign_id: fact.campaign_id,
        currency: fact.currency,
        spend_local: Number(fact.spend_local),
        impressions: Number(fact.impressions),
        clicks: Number(fact.clicks),
        platform_conversions: Number(fact.platform_conversions),
        platform_revenue_local: Number(fact.platform_revenue_local),
        fx_rate: rate,
        spend_usd: spendUsd,
        platform_revenue_usd: platformUsd,
        factor_value: factor,
        factor_source: cellFactor ? cellFactor.source : "missing",
        incremental_revenue_usd: incrementalUsd,
        incremental_profit_usd: incrementalProfitUsd,
      });
    });

    Object.keys(campaigns).forEach((id) => {
      const campaign = campaigns[id];
      campaign.platform_roas = campaign.spend ? campaign.platform / campaign.spend : 0;
      campaign.iroas = campaign.spend ? campaign.incremental / campaign.spend : 0;
      campaign.incremental_profit = campaign.incremental * MARGIN - campaign.spend;
    });

    const coverage = { exact: 0, proxy: 0, uncalibrated: 0, total: 0, cells: [] };
    Object.keys(selectedCellKeys).forEach((key) => {
      const info = factors.cells[key];
      const source = info ? info.source : "uncalibrated";
      coverage[source] += 1;
      coverage.total += 1;
      coverage.cells.push({
        key: key,
        source: source,
      });
    });
    coverage.cells.sort((a, b) => {
      const am = MARKETS.indexOf(a.key.split("|")[0]);
      const bm = MARKETS.indexOf(b.key.split("|")[0]);
      if (am !== bm) {
        return am - bm;
      }
      return CHANNELS.indexOf(a.key.split("|")[1]) - CHANNELS.indexOf(b.key.split("|")[1]);
    });

    return {
      start: start,
      end: end,
      cutoff: end,
      factors: factors,
      hasData: rows.length > 0,
      rowCount: rows.length,
      spend: spend,
      platform: platform,
      incremental: incremental,
      incrementalProfit: incremental * MARGIN - spend,
      platformRoas: spend ? platform / spend : 0,
      iroas: spend ? incremental / spend : 0,
      daily: daily,
      byChannel: byChannel,
      byMarket: byMarket,
      cells: cells,
      campaigns: Object.keys(campaigns)
        .map((id) => campaigns[id])
        .sort((a, b) => b.spend - a.spend),
      coverage: coverage,
      rows: rows,
    };
  }

  const CURVES = {};
  DATA.curves.forEach((row) => {
    CURVES[row.channel] = {
      S: Number(row.saturation_revenue_usd),
      K: Number(row.half_saturation_spend_usd),
      min: Number(row.min_budget_usd),
      max: Number(row.max_budget_usd),
    };
  });
  const BUDGET = {};
  DATA.budgetPlan.forEach((row) => {
    BUDGET[row.channel] = Number(row.monthly_budget_usd);
  });
  const PLAN_TOTAL = CHANNELS.reduce((sum, ch) => sum + BUDGET[ch], 0);
  const MIN_TOTAL = CHANNELS.reduce((sum, ch) => sum + CURVES[ch].min, 0);
  const MAX_TOTAL = CHANNELS.reduce((sum, ch) => sum + CURVES[ch].max, 0);

  function channelRevenue(channel, budget) {
    if (budget <= 0) {
      return 0;
    }
    const curve = CURVES[channel];
    return curve.S * (1 - Math.exp(-budget / curve.K));
  }

  function channelMarginal(channel, budget) {
    const curve = CURVES[channel];
    return (curve.S / curve.K) * Math.exp(-budget / curve.K);
  }

  function currentPlan() {
    return CHANNELS.map((channel) => ({
      channel: channel,
      budget: BUDGET[channel],
      revenue: channelRevenue(channel, BUDGET[channel]),
      marginal: channelMarginal(channel, BUDGET[channel]),
    }));
  }

  function currentPlanMetrics() {
    const revenue = CHANNELS.reduce((sum, ch) => sum + channelRevenue(ch, BUDGET[ch]), 0);
    return {
      total: PLAN_TOTAL,
      revenue: revenue,
      profit: revenue * MARGIN - PLAN_TOTAL,
      rows: currentPlan(),
    };
  }

  function emptyInfeasible(reason, total, locked, lockedTotal) {
    return {
      feasible: false,
      reason: reason,
      total: total,
      locked: locked.slice(),
      lockedTotal: lockedTotal,
      allocation: {},
      rows: CHANNELS.map((channel) => ({
        channel: channel,
        locked: locked.indexOf(channel) !== -1,
        current: BUDGET[channel],
        recommended: null,
        delta: null,
        marginal: null,
      })),
    };
  }

  /**
   * Maximize total incremental revenue under fixed total spend, channel
   * floors/caps and a set of locked channels.  The static response curves are
   * supplied inputs; no MMM refit is attempted here.
   */
  function optimizeBudget(locks, total) {
    const locked = CHANNELS.filter((channel) => (locks || []).indexOf(channel) !== -1);
    const unlocked = CHANNELS.filter((channel) => locked.indexOf(channel) === -1);
    const lockedTotal = locked.reduce((sum, ch) => sum + BUDGET[ch], 0);
    const remaining = total - lockedTotal;
    const minRemaining = unlocked.reduce((sum, ch) => sum + CURVES[ch].min, 0);
    const maxRemaining = unlocked.reduce((sum, ch) => sum + CURVES[ch].max, 0);

    if (remaining < minRemaining - 1e-7) {
      return emptyInfeasible(
        "总预算低于锁定渠道预算与未锁定渠道预算下限之和。请提高总预算或解锁渠道。",
        total,
        locked,
        lockedTotal
      );
    }
    if (remaining > maxRemaining + 1e-7) {
      return emptyInfeasible(
        "总预算高于锁定渠道预算与未锁定渠道预算上限之和。请降低总预算、提高上限或解锁渠道。",
        total,
        locked,
        lockedTotal
      );
    }

    const allocation = {};
    locked.forEach((ch) => {
      allocation[ch] = BUDGET[ch];
    });

    if (!unlocked.length) {
      if (Math.abs(remaining) > 1e-6) {
        return emptyInfeasible(
          "所有渠道均已锁定；总预算必须等于锁定预算合计。",
          total,
          locked,
          lockedTotal
        );
      }
    } else {
      const lamLow = Math.min.apply(
        null,
        unlocked.map((ch) => CURVES[ch].S / (CURVES[ch].K * Math.exp(CURVES[ch].max / CURVES[ch].K)))
      );
      const lamHigh = Math.max.apply(
        null,
        unlocked.map((ch) => CURVES[ch].S / (CURVES[ch].K * Math.exp(CURVES[ch].min / CURVES[ch].K)))
      );
      const budgetAt = (ch, lam) => {
        const curve = CURVES[ch];
        const raw = curve.K * Math.log(curve.S / (curve.K * lam));
        return clamp(raw, curve.min, curve.max);
      };
      let low = lamLow;
      let high = lamHigh;
      for (let i = 0; i < 120; i += 1) {
        const mid = (low + high) / 2;
        const used = unlocked.reduce((sum, ch) => sum + budgetAt(ch, mid), 0);
        if (used > remaining) {
          low = mid;
        } else {
          high = mid;
        }
      }
      const lam = (low + high) / 2;
      unlocked.forEach((ch) => {
        allocation[ch] = budgetAt(ch, lam);
      });
    }

    const revenue = CHANNELS.reduce((sum, ch) => sum + channelRevenue(ch, allocation[ch]), 0);
    const rows = CHANNELS.map((channel) => ({
      channel: channel,
      locked: locked.indexOf(channel) !== -1,
      current: BUDGET[channel],
      recommended: allocation[channel],
      delta: allocation[channel] - BUDGET[channel],
      marginal: channelMarginal(channel, allocation[channel]),
    }));
    return {
      feasible: true,
      reason: "",
      total: total,
      locked: locked.slice(),
      lockedTotal: lockedTotal,
      allocation: allocation,
      revenue: revenue,
      profit: revenue * MARGIN - total,
      currentRevenue: currentPlanMetrics().revenue,
      lift: revenue - currentPlanMetrics().revenue,
      rows: rows,
    };
  }

  function formatUsd(value, decimals) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      return "—";
    }
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: decimals || 0,
      maximumFractionDigits: decimals || 0,
    }).format(Number(value));
  }

  function formatSignedUsd(value, decimals) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      return "—";
    }
    const abs = formatUsd(Math.abs(Number(value)), decimals || 0);
    if (Number(value) > 0) {
      return "+" + abs;
    }
    if (Number(value) < 0) {
      return "−" + abs;
    }
    return abs;
  }

  function formatRoas(value) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      return "—";
    }
    return Number(value).toFixed(2) + "x";
  }

  function formatInteger(value) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      return "—";
    }
    return new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Number(value));
  }

  function formatChartK(value) {
    if (Math.abs(value) >= 1000000) {
      return "$" + (value / 1000000).toFixed(1) + "M";
    }
    if (Math.abs(value) >= 1000) {
      return "$" + Math.round(value / 1000) + "k";
    }
    return "$" + Math.round(value);
  }

  function shortDate(isoDate) {
    return isoDate ? isoDate.slice(5).replace("-", "/") : "";
  }

  global.ADEngine = {
    DATA: DATA,
    META: META,
    MARGIN: MARGIN,
    MARKETS: MARKETS,
    CHANNELS: CHANNELS,
    MARKET_LABELS: MARKET_LABELS,
    CHANNEL_LABELS: CHANNEL_LABELS,
    CURVES: CURVES,
    BUDGET: BUDGET,
    PLAN_TOTAL: PLAN_TOTAL,
    MIN_TOTAL: MIN_TOTAL,
    MAX_TOTAL: MAX_TOTAL,
    testFactor: testFactor,
    factorMap: factorMap,
    summarize: summarize,
    currentPlan: currentPlan,
    currentPlanMetrics: currentPlanMetrics,
    optimizeBudget: optimizeBudget,
    channelRevenue: channelRevenue,
    channelMarginal: channelMarginal,
    formatUsd: formatUsd,
    formatSignedUsd: formatSignedUsd,
    formatRoas: formatRoas,
    formatInteger: formatInteger,
    formatChartK: formatChartK,
    shortDate: shortDate,
    clamp: clamp,
  };
})(window);
