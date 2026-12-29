/* Native SVG/CSS chart renderers for the Incrementality Desk reference. */
(function (global) {
  "use strict";

  const E = global.ADEngine;
  const SVG_NS = "http://www.w3.org/2000/svg";

  function svgEl(name, attrs, text) {
    const node = document.createElementNS(SVG_NS, name);
    if (attrs) {
      Object.keys(attrs).forEach((key) => {
        node.setAttribute(key, String(attrs[key]));
      });
    }
    if (text !== undefined) {
      node.textContent = String(text);
    }
    return node;
  }

  function niceMax(value) {
    if (!(value > 0)) {
      return 1;
    }
    const exp = Math.floor(Math.log10(value));
    const base = Math.pow(10, exp);
    const fraction = value / base;
    let nice;
    if (fraction <= 1) {
      nice = 1;
    } else if (fraction <= 2) {
      nice = 2;
    } else if (fraction <= 2.5) {
      nice = 2.5;
    } else if (fraction <= 5) {
      nice = 5;
    } else {
      nice = 10;
    }
    return nice * base;
  }

  function drawTrend(container, summary) {
    if (!container) {
      return false;
    }
    const dates = Object.keys(summary.daily).sort();
    if (!dates.length || !summary.hasData) {
      container.replaceChildren();
      return false;
    }
    const width = Math.max(280, Math.floor(container.clientWidth || 620));
    const height = width < 480 ? 270 : 300;
    const left = width < 480 ? 48 : 58;
    const right = 16;
    const top = 18;
    const bottom = 34;
    const plotW = width - left - right;
    const plotH = height - top - bottom;
    const series = [
      { key: "spend", label: "花费", color: "#ac7b2d" },
      { key: "platform", label: "平台收入", color: "#1e665a" },
      { key: "incremental", label: "增量收入", color: "#c9563f" },
    ];
    let maxValue = 0;
    dates.forEach((date) => {
      const row = summary.daily[date];
      maxValue = Math.max(maxValue, row.spend, row.platform, row.incremental);
    });
    const yMax = niceMax(maxValue);
    const n = dates.length;
    const xAt = (i) => (n === 1 ? left + plotW / 2 : left + (i / (n - 1)) * plotW);
    const yAt = (value) => top + plotH - (value / yMax) * plotH;

    const svg = svgEl("svg", {
      viewBox: "0 0 " + width + " " + height,
      role: "img",
      "aria-labelledby": "trend-svg-title trend-svg-desc",
      focusable: "false",
    });
    svg.appendChild(svgEl("title", { id: "trend-svg-title" }, "每日花费、平台归因收入与增量收入趋势"));
    svg.appendChild(
      svgEl(
        "desc",
        { id: "trend-svg-desc" },
        "折线图，横轴为日期，纵轴为美元。三条线分别表示花费、平台归因收入和增量收入。"
      )
    );

    for (let t = 0; t <= 4; t += 1) {
      const value = (yMax / 4) * t;
      const y = yAt(value);
      svg.appendChild(
        svgEl("line", {
          x1: left,
          x2: width - right,
          y1: y,
          y2: y,
          stroke: t === 0 ? "#b6aa93" : "#ddd4c3",
          "stroke-width": t === 0 ? 1 : 1,
          "stroke-dasharray": t === 0 ? "0" : "2 4",
        })
      );
      svg.appendChild(
        svgEl(
          "text",
          {
            x: left - 8,
            y: y + 3,
            "text-anchor": "end",
            fill: "#60675e",
            "font-family": "Cascadia Mono, Consolas, monospace",
            "font-size": width < 480 ? 8.5 : 9.5,
          },
          E.formatChartK(value)
        )
      );
    }

    const xTickCount = width < 440 || n < 5 ? 3 : 5;
    for (let i = 0; i < xTickCount; i += 1) {
      const idx = Math.round((i * (n - 1)) / (xTickCount - 1));
      const x = xAt(idx);
      svg.appendChild(
        svgEl(
          "text",
          {
            x: x,
            y: height - 10,
            "text-anchor": i === 0 ? "start" : i === xTickCount - 1 ? "end" : "middle",
            fill: "#60675e",
            "font-family": "Cascadia Mono, Consolas, monospace",
            "font-size": width < 480 ? 8.5 : 9.5,
          },
          E.shortDate(dates[idx])
        )
      );
    }

    series.forEach((entry) => {
      const points = dates
        .map((date, i) => {
          const row = summary.daily[date];
          return xAt(i).toFixed(2) + "," + yAt(row[entry.key]).toFixed(2);
        })
        .join(" ");
      if (n === 1) {
        const row = summary.daily[dates[0]];
        svg.appendChild(
          svgEl("circle", {
            cx: xAt(0),
            cy: yAt(row[entry.key]),
            r: 3.2,
            fill: entry.color,
          })
        );
      } else {
        svg.appendChild(
          svgEl("polyline", {
            points: points,
            fill: "none",
            stroke: entry.color,
            "stroke-width": 2,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "data-series": entry.key,
          })
        );
      }
    });

    const bandW = Math.max(3, plotW / Math.max(1, n - 1));
    dates.forEach((date, i) => {
      const row = summary.daily[date];
      const band = svgEl("rect", {
        x: Math.max(left, xAt(i) - bandW / 2),
        y: top,
        width: bandW,
        height: plotH,
        fill: "transparent",
        "pointer-events": "all",
      });
      band.appendChild(
        svgEl(
          "title",
          {},
          date +
            " · 花费 " +
            E.formatUsd(row.spend) +
            " · 平台收入 " +
            E.formatUsd(row.platform) +
            " · 增量收入 " +
            E.formatUsd(row.incremental)
        )
      );
      svg.appendChild(band);
    });

    container.replaceChildren(svg);
    return true;
  }

  function drawEfficiency(container, summary) {
    if (!container) {
      return false;
    }
    const channels = E.CHANNELS.filter((channel) => summary.byChannel[channel].rows > 0);
    if (!channels.length || !summary.hasData) {
      container.replaceChildren();
      return false;
    }
    const width = Math.max(280, Math.floor(container.clientWidth || 440));
    const compact = width < 480;
    const height = Math.max(250, 26 + channels.length * 37 + 32);
    const left = compact ? 68 : 82;
    const right = 18;
    const top = 14;
    const bottom = 30;
    const plotW = width - left - right;
    const plotH = height - top - bottom;
    let maxValue = 0;
    channels.forEach((channel) => {
      maxValue = Math.max(maxValue, summary.byChannel[channel].platform / summary.byChannel[channel].spend, summary.byChannel[channel].incremental / summary.byChannel[channel].spend);
    });
    const xMax = Math.max(2, Math.ceil(maxValue / 2) * 2);
    const xAt = (value) => left + (value / xMax) * plotW;

    const svg = svgEl("svg", {
      viewBox: "0 0 " + width + " " + height,
      role: "img",
      "aria-labelledby": "efficiency-svg-title efficiency-svg-desc",
      focusable: "false",
    });
    svg.appendChild(svgEl("title", { id: "efficiency-svg-title" }, "各渠道平台 ROAS 与增量 ROAS 对照"));
    svg.appendChild(
      svgEl(
        "desc",
        { id: "efficiency-svg-desc" },
        "横向条形图：每个渠道展示平台 ROAS 与增量 ROAS 两根条形，横轴为回报倍数。"
      )
    );

    for (let t = 0; t <= 4; t += 1) {
      const value = (xMax / 4) * t;
      const x = xAt(value);
      svg.appendChild(
        svgEl("line", {
          x1: x,
          x2: x,
          y1: top,
          y2: top + plotH,
          stroke: "#ddd4c3",
          "stroke-width": 1,
          "stroke-dasharray": t === 0 ? "0" : "2 4",
        })
      );
      svg.appendChild(
        svgEl(
          "text",
          {
            x: x,
            y: height - 10,
            "text-anchor": "middle",
            fill: "#60675e",
            "font-family": "Cascadia Mono, Consolas, monospace",
            "font-size": compact ? 8 : 9,
          },
          value.toFixed(value === 0 ? 0 : 1) + "x"
        )
      );
    }

    channels.forEach((channel, index) => {
      const row = summary.byChannel[channel];
      const platformRoas = row.spend ? row.platform / row.spend : 0;
      const iroas = row.spend ? row.incremental / row.spend : 0;
      const groupTop = top + index * 37;
      svg.appendChild(
        svgEl("rect", {
          x: 0,
          y: groupTop - 3,
          width: width,
          height: 35,
          fill: index % 2 === 0 ? "#f4eee2" : "transparent",
        })
      );
      svg.appendChild(
        svgEl(
          "text",
          {
            x: left - 8,
            y: groupTop + 17,
            "text-anchor": "end",
            fill: "#102a25",
            "font-family": "Avenir Next, Segoe UI, Microsoft YaHei, sans-serif",
            "font-size": compact ? 10 : 11,
            "font-weight": 600,
          },
          E.CHANNEL_LABELS[channel]
        )
      );
      const bars = [
        { value: platformRoas, y: groupTop + 3, color: "#1e665a" },
        { value: iroas, y: groupTop + 17, color: "#c9563f" },
      ];
      bars.forEach((bar) => {
        const barWidth = Math.max(0.5, xAt(bar.value) - left);
        svg.appendChild(
          svgEl("rect", {
            x: left,
            y: bar.y,
            width: barWidth,
            height: 11,
            fill: bar.color,
          })
        );
      });
      const wrapper = svgEl("rect", {
        x: 0,
        y: groupTop - 3,
        width: width,
        height: 35,
        fill: "transparent",
        "pointer-events": "all",
      });
      wrapper.appendChild(
        svgEl(
          "title",
          {},
          E.CHANNEL_LABELS[channel] +
            " · 平台 ROAS " +
            platformRoas.toFixed(2) +
            "x · iROAS " +
            iroas.toFixed(2) +
            "x · 花费 " +
            E.formatUsd(row.spend)
        )
      );
      svg.appendChild(wrapper);
    });

    container.replaceChildren(svg);
    return true;
  }

  function heatClass(value) {
    if (value >= 4) {
      return "heat-4";
    }
    if (value >= 3) {
      return "heat-3";
    }
    if (value >= 2) {
      return "heat-2";
    }
    if (value >= 1) {
      return "heat-1";
    }
    return "heat-0";
  }

  const SHORT_CHANNEL = {
    brand_search: "品牌",
    paid_search: "效果",
    paid_social: "社交",
    programmatic: "程序",
    online_video: "视频",
    affiliate: "联盟",
  };

  function drawHeatmap(container, summary) {
    if (!container) {
      return false;
    }
    const markets = E.MARKETS.filter((market) => summary.byMarket[market].rows > 0);
    const channels = E.CHANNELS.filter((channel) => summary.byChannel[channel].rows > 0);
    if (!markets.length || !channels.length || !summary.hasData) {
      container.replaceChildren();
      return false;
    }
    const compact = container.clientWidth < 560;

    const table = document.createElement("table");
    table.className = "heatmap" + (compact ? " heatmap--compact" : "");
    table.style.minWidth = compact ? "0" : Math.max(420, 94 + channels.length * 82) + "px";
    table.setAttribute("aria-label", "市场与渠道的增量 ROAS 对照");

    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    const corner = document.createElement("th");
    corner.className = "heat-head heat-head--row";
    corner.scope = "col";
    corner.textContent = "市场";
    headRow.appendChild(corner);
    channels.forEach((channel) => {
      const th = document.createElement("th");
      th.className = "heat-head";
      th.scope = "col";
      th.textContent = compact ? SHORT_CHANNEL[channel] || E.CHANNEL_LABELS[channel] : E.CHANNEL_LABELS[channel];
      th.title = E.CHANNEL_LABELS[channel];
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    markets.forEach((market) => {
      const tr = document.createElement("tr");
      const rowHead = document.createElement("th");
      rowHead.className = "heat-row-label";
      rowHead.scope = "row";
      rowHead.textContent = E.MARKET_LABELS[market];
      tr.appendChild(rowHead);
      channels.forEach((channel) => {
        const key = market + "|" + channel;
        const cell = summary.cells[key];
        const td = document.createElement("td");
        const factorInfo = summary.factors.cells[key];
        const source = factorInfo ? factorInfo.source : "uncalibrated";
        const value = cell && cell.spend ? cell.incremental / cell.spend : null;
        if (value === null || !cell) {
          td.className = "heat-cell heat-na";
          td.textContent = "—";
          td.setAttribute("aria-label", E.MARKET_LABELS[market] + " " + E.CHANNEL_LABELS[channel] + "：无数据");
        } else {
          td.className = "heat-cell " + heatClass(value);
          td.textContent = value.toFixed(2);
          td.dataset.value = String(value);
          td.dataset.source = source;
          td.title =
            E.MARKET_LABELS[market] +
            " × " +
            E.CHANNEL_LABELS[channel] +
            " · iROAS " +
            value.toFixed(2) +
            "x" +
            (source === "proxy" ? " · 代理校准" : "") +
            " · 花费 " +
            E.formatUsd(cell.spend);
          td.setAttribute(
            "aria-label",
            E.MARKET_LABELS[market] +
              " " +
              E.CHANNEL_LABELS[channel] +
              "：iROAS " +
              value.toFixed(2) +
              (source === "proxy" ? "，代理校准" : "")
          );
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    container.replaceChildren(table);
    return true;
  }

  global.ADCharts = {
    drawTrend: drawTrend,
    drawEfficiency: drawEfficiency,
    drawHeatmap: drawHeatmap,
  };
})(window);
