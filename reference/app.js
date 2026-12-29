/* DOM controller for the Incrementality Desk reference. */
(function () {
  "use strict";

  const E = window.ADEngine;
  const C = window.ADCharts;
  const META = E.META;

  const state = {
    view: "review",
    filters: {
      start: META.analysis_start,
      end: META.analysis_end,
      market: "",
      channel: "",
      search: "",
    },
    sort: { key: "spend", direction: "desc" },
    summary: null,
    plan: {
      total: E.PLAN_TOTAL,
      result: null,
    },
    chartsFrame: null,
  };

  const $ = (id) => document.getElementById(id);

  function setText(id, text) {
    const node = $(id);
    if (node) {
      node.textContent = text;
    }
  }

  function setDataValue(id, value) {
    const node = $(id);
    if (!node) {
      return;
    }
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      node.dataset.value = "";
    } else {
      node.dataset.value = String(value);
    }
  }

  function fillSelect(select, rows, allLabel) {
    select.replaceChildren();
    const all = document.createElement("option");
    all.value = "";
    all.textContent = allLabel;
    select.appendChild(all);
    rows.forEach((row) => {
      const option = document.createElement("option");
      option.value = row.code;
      option.textContent = row.label;
      select.appendChild(option);
    });
  }

  function initFilterControls() {
    fillSelect($("market-filter"), META.markets, "全部市场");
    fillSelect($("channel-filter"), META.channels, "全部渠道");

    const start = $("date-start");
    const end = $("date-end");
    start.min = META.analysis_start;
    start.max = META.analysis_end;
    end.min = META.analysis_start;
    end.max = META.analysis_end;
    start.value = state.filters.start;
    end.value = state.filters.end;
    $("campaign-search").value = "";

    start.addEventListener("change", refreshReview);
    end.addEventListener("change", refreshReview);
    $("market-filter").addEventListener("change", refreshReview);
    $("channel-filter").addEventListener("change", refreshReview);
    $("campaign-search").addEventListener("input", refreshReview);
    $("reset-filters").addEventListener("click", () => {
      state.filters = {
        start: META.analysis_start,
        end: META.analysis_end,
        market: "",
        channel: "",
        search: "",
      };
      start.value = META.analysis_start;
      end.value = META.analysis_end;
      $("market-filter").value = "";
      $("channel-filter").value = "";
      $("campaign-search").value = "";
      refreshReview();
      start.focus();
    });
  }

  function readFilters() {
    state.filters.start = $("date-start").value || META.analysis_start;
    state.filters.end = $("date-end").value || META.analysis_end;
    state.filters.market = $("market-filter").value;
    state.filters.channel = $("channel-filter").value;
    state.filters.search = $("campaign-search").value;
  }

  function refreshReview() {
    readFilters();
    const invalid = state.filters.start > state.filters.end;
    $("range-error").hidden = !invalid;
    const summary = E.summarize({
      start: state.filters.start,
      end: state.filters.end,
      market: state.filters.market,
      channel: state.filters.channel,
      search: state.filters.search,
    });
    state.summary = summary;
    renderReview(summary);
    if (state.view === "review") {
      redrawCharts(summary);
    }
  }

  function setKpi(key, value, text, className) {
    const node = document.querySelector('[data-kpi="' + key + '"]');
    if (!node) {
      return;
    }
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      node.textContent = "—";
      node.dataset.value = "";
    } else {
      node.textContent = text;
      node.dataset.value = String(value);
    }
    node.classList.remove("is-negative", "is-positive");
    if (className) {
      node.classList.add(className);
    }
  }

  function renderReview(summary) {
    const invalid = state.filters.start > state.filters.end;
    $("range-note").textContent = state.filters.start + " → " + state.filters.end;
    if (invalid) {
      $("range-note").textContent = "日期区间无效";
    }
    const latest = summary.factors.latest;
    if (latest) {
      $("cutoff-note").textContent = "校准批次 " + latest.round + " · 截至 " + latest.end_date;
      $("cutoff-note").dataset.round = latest.round;
      $("cutoff-note").dataset.end = latest.end_date;
    } else {
      $("cutoff-note").textContent = "尚无已完成测试";
      $("cutoff-note").dataset.round = "";
      $("cutoff-note").dataset.end = "";
    }

    const cov = summary.coverage;
    const coverage = $("calibration-note");
    coverage.dataset.exact = String(cov.exact);
    coverage.dataset.proxy = String(cov.proxy);
    coverage.dataset.uncalibrated = String(cov.uncalibrated);
    if (!cov.total) {
      coverage.textContent = "当前筛选下没有可校准的市场 × 渠道单元。";
    } else {
      const proxyLabels = cov.cells
        .filter((cell) => cell.source === "proxy")
        .map((cell) => {
          const parts = cell.key.split("|");
          return MARKET_LABEL(parts[0]) + "·" + CHANNEL_LABEL(parts[1]);
        });
      const uncalibrated = cov.uncalibrated ? "；有 " + cov.uncalibrated + " 个单元不可校准" : "";
      coverage.textContent =
        "单元校准：" +
        cov.exact +
        " 实测 · " +
        cov.proxy +
        " 代理 · " +
        cov.uncalibrated +
        " 未校准" +
        (proxyLabels.length ? "；代理：" + proxyLabels.join("、") : "") +
        uncalibrated;
    }

    if (!summary.hasData) {
      $("result-count").textContent = invalid ? "日期区间无效" : "没有符合筛选条件的记录";
      setKpi("spend", null, "—");
      setKpi("platform_revenue", null, "—");
      setKpi("incremental_revenue", null, "—");
      setKpi("platform_roas", null, "—");
      setKpi("iroas", null, "—");
      setKpi("incremental_profit", null, "—");
    } else {
      $("result-count").textContent =
        E.formatInteger(summary.rowCount) + " 条日级记录 · " + E.formatInteger(summary.campaigns.length) + " 个广告系列";
      setKpi("spend", summary.spend, E.formatUsd(summary.spend));
      setKpi("platform_revenue", summary.platform, E.formatUsd(summary.platform));
      setKpi("incremental_revenue", summary.incremental, E.formatUsd(summary.incremental));
      setKpi("platform_roas", summary.platformRoas, E.formatRoas(summary.platformRoas));
      setKpi("iroas", summary.iroas, E.formatRoas(summary.iroas));
      setKpi(
        "incremental_profit",
        summary.incrementalProfit,
        E.formatUsd(summary.incrementalProfit),
        summary.incrementalProfit < 0 ? "is-negative" : ""
      );
    }

    renderTable(summary);
    $("export-detail").disabled = !summary.hasData;
  }

  function MARKET_LABEL(code) {
    return E.MARKET_LABELS[code] || code;
  }

  function CHANNEL_LABEL(code) {
    return E.CHANNEL_LABELS[code] || code;
  }

  function syncSortHeaders() {
    document.querySelectorAll("#campaign-table thead th").forEach((th) => {
      const button = th.querySelector("button[data-sort]");
      if (!button) {
        return;
      }
      const active = button.dataset.sort === state.sort.key;
      th.setAttribute("aria-sort", active ? (state.sort.direction === "asc" ? "ascending" : "descending") : "none");
    });
  }

  function sortCampaigns(campaigns) {
    const key = state.sort.key;
    const direction = state.sort.direction === "asc" ? 1 : -1;
    return campaigns.slice().sort((a, b) => {
      const av = a[key];
      const bv = b[key];
      if (typeof av === "string" || typeof bv === "string") {
        return String(av).localeCompare(String(bv)) * direction;
      }
      if (av === bv) {
        return a.campaign_id.localeCompare(b.campaign_id);
      }
      return (av - bv) * direction;
    });
  }

  function addCell(tr, text, className, value) {
    const td = document.createElement("td");
    td.textContent = text;
    if (className) {
      td.className = className;
    }
    if (value !== undefined) {
      td.dataset.value = String(value);
    }
    tr.appendChild(td);
    return td;
  }

  function renderTable(summary) {
    const tbody = $("campaign-body");
    tbody.replaceChildren();
    if (!summary.hasData) {
      const row = document.createElement("tr");
      const td = document.createElement("td");
      td.className = "table-empty";
      td.colSpan = 6;
      td.textContent = state.filters.start > state.filters.end ? "请先修正日期区间" : "没有匹配的广告系列";
      row.appendChild(td);
      tbody.appendChild(row);
      $("campaign-count").textContent = "没有可显示的广告系列。";
      syncSortHeaders();
      return;
    }
    const rows = sortCampaigns(summary.campaigns);
    rows.forEach((campaign) => {
      const tr = document.createElement("tr");
      tr.dataset.campaign = campaign.campaign_id;
      const campaignTd = document.createElement("td");
      const id = document.createElement("span");
      id.className = "campaign-id";
      id.textContent = campaign.campaign_id;
      const meta = document.createElement("span");
      meta.className = "campaign-meta";
      meta.textContent = MARKET_LABEL(campaign.market) + " · " + CHANNEL_LABEL(campaign.channel);
      campaignTd.appendChild(id);
      campaignTd.appendChild(meta);
      tr.appendChild(campaignTd);
      addCell(tr, E.formatUsd(campaign.spend), "num", campaign.spend);
      addCell(tr, E.formatRoas(campaign.platform_roas), "num", campaign.platform_roas);
      addCell(tr, E.formatRoas(campaign.iroas), "num", campaign.iroas);
      addCell(tr, E.formatUsd(campaign.incremental), "num", campaign.incremental);
      addCell(tr, E.formatUsd(campaign.incremental_profit), "num", campaign.incremental_profit);
      tbody.appendChild(tr);
    });
    $("campaign-count").textContent =
      "当前筛选下 " +
      E.formatInteger(rows.length) +
      " 个广告系列 · 按" +
      (state.sort.key === "campaign_id"
        ? "广告系列"
        : {
            spend: "花费",
            platform_roas: "平台 ROAS",
            iroas: "iROAS",
            incremental: "增量收入",
            incremental_profit: "增量利润",
          }[state.sort.key]) +
      (state.sort.direction === "asc" ? "升序" : "降序") +
      "。";
    syncSortHeaders();
  }

  function redrawCharts(summary) {
    if (!summary) {
      return;
    }
    const trendWrap = $("trend-chart-wrap");
    const efficiencyWrap = $("efficiency-chart-wrap");
    const heatmapWrap = $("heatmap-wrap");
    const trendEmpty = $("trend-empty");
    const efficiencyEmpty = $("efficiency-empty");
    const heatmapEmpty = $("heatmap-empty");
    const heatmap = $("heatmap");

    trendWrap.hidden = false;
    efficiencyWrap.hidden = false;
    heatmapWrap.hidden = false;
    trendEmpty.hidden = true;
    efficiencyEmpty.hidden = true;
    heatmapEmpty.hidden = true;

    const trendOk = C.drawTrend(trendWrap, summary);
    const efficiencyOk = C.drawEfficiency(efficiencyWrap, summary);
    const heatmapOk = C.drawHeatmap(heatmap, summary);
    trendWrap.hidden = !trendOk;
    efficiencyWrap.hidden = !efficiencyOk;
    heatmapWrap.hidden = !heatmapOk;
    trendEmpty.hidden = trendOk;
    efficiencyEmpty.hidden = efficiencyOk;
    heatmapEmpty.hidden = heatmapOk;
  }

  function scheduleChartRedraw() {
    if (state.chartsFrame || state.view !== "review" || !state.summary) {
      return;
    }
    state.chartsFrame = window.requestAnimationFrame(() => {
      state.chartsFrame = null;
      if (state.view === "review" && state.summary) {
        redrawCharts(state.summary);
      }
    });
  }

  function initTableEvents() {
    document.querySelectorAll("#campaign-table button[data-sort]").forEach((button) => {
      button.addEventListener("click", () => {
        const key = button.dataset.sort;
        if (state.sort.key === key) {
          state.sort.direction = state.sort.direction === "desc" ? "asc" : "desc";
        } else {
          state.sort.key = key;
          state.sort.direction = "desc";
        }
        if (state.summary) {
          renderTable(state.summary);
        }
      });
    });
  }

  function csvCell(value) {
    const text = value === null || value === undefined ? "" : String(value);
    if (/[",\r\n]/.test(text)) {
      return '"' + text.replace(/"/g, '""') + '"';
    }
    return text;
  }

  function exportDetailCsv() {
    if (!state.summary || !state.summary.hasData) {
      return;
    }
    const columns = [
      "date",
      "market",
      "channel",
      "campaign_id",
      "currency",
      "spend_local",
      "fx_rate",
      "spend_usd",
      "impressions",
      "clicks",
      "platform_conversions",
      "platform_revenue_local",
      "platform_revenue_usd",
      "factor_value",
      "factor_source",
      "incremental_revenue_usd",
      "incremental_profit_usd",
    ];
    const lines = [columns.join(",")];
    state.summary.rows.forEach((row) => {
      const values = [
        row.date,
        row.market,
        row.channel,
        row.campaign_id,
        row.currency,
        row.spend_local,
        row.fx_rate,
        row.spend_usd.toFixed(6),
        row.impressions,
        row.clicks,
        row.platform_conversions,
        row.platform_revenue_local,
        row.platform_revenue_usd.toFixed(6),
        row.factor_value === null ? "" : row.factor_value.toFixed(8),
        row.factor_source,
        row.incremental_revenue_usd.toFixed(6),
        row.incremental_profit_usd.toFixed(6),
      ];
      lines.push(values.map(csvCell).join(","));
    });
    const blob = new Blob(["\ufeff" + lines.join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "incrementality-detail.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function initExport() {
    $("export-detail").addEventListener("click", exportDetailCsv);
  }

  function buildPlan() {
    const body = $("plan-body");
    const slider = $("total-budget");
    slider.min = E.MIN_TOTAL;
    slider.max = E.MAX_TOTAL;
    slider.value = E.PLAN_TOTAL;
    setText("budget-min", E.formatUsd(E.MIN_TOTAL));
    setText("budget-max", E.formatUsd(E.MAX_TOTAL));

    E.CHANNELS.forEach((channel) => {
      const tr = document.createElement("tr");
      tr.dataset.planChannel = channel;
      const channelTd = document.createElement("td");
      const wrapper = document.createElement("div");
      wrapper.className = "plan-channel";
      const name = document.createElement("span");
      name.textContent = CHANNEL_LABEL(channel);
      const lockState = document.createElement("small");
      lockState.dataset.lockState = channel;
      wrapper.appendChild(name);
      wrapper.appendChild(lockState);
      channelTd.appendChild(wrapper);
      tr.appendChild(channelTd);

      const lockTd = document.createElement("td");
      const label = document.createElement("label");
      label.className = "lock-label";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.id = "lock-" + channel;
      checkbox.dataset.lock = channel;
      checkbox.checked = META.default_locked_channels.indexOf(channel) !== -1;
      checkbox.setAttribute("aria-label", "锁定" + CHANNEL_LABEL(channel) + "预算");
      const labelText = document.createElement("span");
      labelText.textContent = "锁定";
      label.appendChild(checkbox);
      label.appendChild(labelText);
      lockTd.appendChild(label);
      tr.appendChild(lockTd);

      const current = document.createElement("td");
      current.className = "num";
      current.dataset.plan = "current";
      current.dataset.label = "当前计划";
      current.dataset.value = String(E.BUDGET[channel]);
      current.textContent = E.formatUsd(E.BUDGET[channel]);
      current.setAttribute("aria-label", "当前计划 " + E.formatUsd(E.BUDGET[channel]));
      tr.appendChild(current);

      const labels = { recommended: "建议分配", delta: "变化", marginal: "边际 iROAS" };
      ["recommended", "delta", "marginal"].forEach((kind) => {
        const td = document.createElement("td");
        td.className = "num";
        td.dataset.plan = kind;
        td.dataset.label = labels[kind];
        td.textContent = "—";
        tr.appendChild(td);
      });

      body.appendChild(tr);
    });

    slider.addEventListener("input", updatePlan);
    body.querySelectorAll("input[data-lock]").forEach((checkbox) => {
      checkbox.addEventListener("change", updatePlan);
    });
    $("reset-plan").addEventListener("click", () => {
      slider.value = E.PLAN_TOTAL;
      body.querySelectorAll("input[data-lock]").forEach((checkbox) => {
        checkbox.checked = META.default_locked_channels.indexOf(checkbox.dataset.lock) !== -1;
      });
      updatePlan();
    });
    updatePlan();
  }

  function setPlanValue(id, value, formatter, className) {
    const node = $(id);
    if (value === null || value === undefined || Number.isNaN(Number(value))) {
      node.textContent = "—";
      node.dataset.value = "";
    } else {
      node.textContent = formatter(value);
      node.dataset.value = String(value);
    }
    node.classList.remove("is-negative", "is-positive");
    if (className) {
      node.classList.add(className);
    }
  }

  function updatePlan() {
    const slider = $("total-budget");
    const total = Number(slider.value);
    const locks = Array.from(document.querySelectorAll("input[data-lock]:checked")).map((node) => node.dataset.lock);
    const result = E.optimizeBudget(locks, total);
    state.plan.total = total;
    state.plan.result = result;

    setText("total-budget-value", E.formatUsd(total));
    $("total-budget-value").dataset.value = String(total);
    setText("plan-locked", E.formatUsd(result.lockedTotal));
    $("plan-locked").dataset.value = String(result.lockedTotal);
    $("plan-warning").hidden = result.feasible;
    if (!result.feasible) {
      $("plan-warning").textContent = result.reason;
      setPlanValue("plan-revenue", null, E.formatUsd);
      setPlanValue("plan-profit", null, E.formatUsd);
      setPlanValue("plan-lift", null, E.formatSignedUsd);
      setText(
        "plan-objective",
        "当前输入不可行；不会静默调整输入。请移动总预算或变更锁定状态。"
      );
    } else {
      $("plan-warning").textContent = "";
      setPlanValue("plan-revenue", result.revenue, E.formatUsd);
      setPlanValue("plan-profit", result.profit, E.formatUsd);
      setPlanValue(
        "plan-lift",
        result.lift,
        E.formatSignedUsd,
        result.lift < 0 ? "is-negative" : result.lift > 0 ? "is-positive" : ""
      );
      $("plan-lift").textContent = E.formatSignedUsd(result.lift);
      $("plan-objective").textContent =
        "在总预算、当前锁定与渠道上下限下最大化总增量收入。历史增量口径不参与本预测。";
    }

    result.rows.forEach((row) => {
      const tr = document.querySelector('[data-plan-channel="' + row.channel + '"]');
      tr.classList.toggle("is-locked", row.locked);
      const lockState = tr.querySelector("small[data-lock-state]");
      if (lockState) {
        lockState.textContent = row.locked ? "LOCKED" : "可调整";
      }
      const recommended = tr.querySelector('[data-plan="recommended"]');
      const delta = tr.querySelector('[data-plan="delta"]');
      const marginal = tr.querySelector('[data-plan="marginal"]');
      if (!result.feasible) {
        recommended.textContent = "—";
        recommended.dataset.value = "";
        recommended.setAttribute("aria-label", "建议分配 —");
        delta.textContent = "—";
        delta.dataset.value = "";
        delta.setAttribute("aria-label", "变化 —");
        marginal.textContent = "—";
        marginal.dataset.value = "";
        marginal.setAttribute("aria-label", "边际 iROAS —");
        delta.classList.remove("is-positive", "is-negative");
        return;
      }
      recommended.textContent = E.formatUsd(row.recommended);
      recommended.dataset.value = String(row.recommended);
      recommended.setAttribute("aria-label", "建议分配 " + E.formatUsd(row.recommended));
      delta.textContent = E.formatSignedUsd(row.delta);
      delta.dataset.value = String(row.delta);
      delta.setAttribute("aria-label", "变化 " + E.formatSignedUsd(row.delta));
      delta.classList.remove("is-positive", "is-negative");
      if (row.delta > 0) {
        delta.classList.add("is-positive");
      } else if (row.delta < 0) {
        delta.classList.add("is-negative");
      }
      marginal.textContent = E.formatRoas(row.marginal);
      marginal.dataset.value = String(row.marginal);
      marginal.setAttribute("aria-label", "边际 iROAS " + E.formatRoas(row.marginal));
    });

    $("budget-note").textContent = result.locked.length
      ? "当前锁定 " + result.locked.length + " 个渠道；锁定渠道保留当前计划预算，其余渠道在上下限内重新分配。"
      : "当前没有锁定渠道；所有渠道在总预算与上下限内重新分配。";
  }

  function initCurveTable() {
    const tbody = $("curve-body");
    E.CHANNELS.forEach((channel) => {
      const curve = E.CURVES[channel];
      const tr = document.createElement("tr");
      const name = document.createElement("td");
      name.textContent = CHANNEL_LABEL(channel);
      tr.appendChild(name);
      [
        [curve.S, 0],
        [curve.K, 0],
        [curve.min, 0],
        [curve.max, 0],
      ].forEach(([value]) => {
        const td = document.createElement("td");
        td.className = "num";
        td.textContent = E.formatUsd(value);
        td.dataset.value = String(value);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  function activateView(view, focusTab) {
    state.view = view;
    document.querySelectorAll(".tab").forEach((tab) => {
      const active = tab.dataset.view === view;
      tab.classList.toggle("is-active", active);
      tab.setAttribute("aria-selected", active ? "true" : "false");
      tab.tabIndex = active ? 0 : -1;
    });
    $("panel-review").hidden = view !== "review";
    $("panel-plan").hidden = view !== "plan";
    if (view === "review") {
      window.requestAnimationFrame(() => {
        if (state.summary) {
          redrawCharts(state.summary);
        }
      });
    }
    if (focusTab) {
      const activeTab = document.querySelector('.tab[data-view="' + view + '"]');
      if (activeTab) {
        activeTab.focus();
      }
    }
  }

  function initTabs() {
    const tabs = Array.from(document.querySelectorAll(".tab"));
    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => {
        activateView(tab.dataset.view, false);
      });
      tab.addEventListener("keydown", (event) => {
        let next = null;
        if (event.key === "ArrowRight") {
          next = tabs[(index + 1) % tabs.length];
        } else if (event.key === "ArrowLeft") {
          next = tabs[(index - 1 + tabs.length) % tabs.length];
        } else if (event.key === "Home") {
          next = tabs[0];
        } else if (event.key === "End") {
          next = tabs[tabs.length - 1];
        }
        if (next) {
          event.preventDefault();
          activateView(next.dataset.view, true);
        }
      });
    });
  }

  function initResizeObserver() {
    if (typeof ResizeObserver === "undefined") {
      window.addEventListener("resize", scheduleChartRedraw);
      return;
    }
    const observer = new ResizeObserver(scheduleChartRedraw);
    observer.observe($("trend-chart-wrap"));
    observer.observe($("efficiency-chart-wrap"));
  }

  function init() {
    initFilterControls();
    initTableEvents();
    initExport();
    initTabs();
    initCurveTable();
    buildPlan();
    initResizeObserver();
    refreshReview();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
