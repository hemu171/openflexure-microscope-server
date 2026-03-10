// This file is responsible for rendering the dashboard UI, populating sidebars,
// and initializing charts based on the pre-processed data in DashboardData.
// author: Kny5 (antonio.anaya@kny5.work)
// project: The Open Flexure Microscope (https://openflexure.org/)

/* eslint-env browser */
/* global DashboardData, vis, echarts, switchTab */

// POPULATE SIDEBARS
function renderEventsSidebar() {
  const list = document.getElementById("events-list");
  let html = "";
  ["emit", "on", "off"].forEach((action) => {
    if (!DashboardData.eventLogs[action] || DashboardData.eventLogs[action].length === 0) return;
    html += `<div class="action-group"><h3>${action.toUpperCase()}</h3>`;

    const grouped = {};
    DashboardData.eventLogs[action].forEach((log) => {
      if (!grouped[log.event]) grouped[log.event] = {};
      if (!grouped[log.event][log.file])
        grouped[log.event][log.file] = { comp: log.comp, lines: [] };
      grouped[log.event][log.file].lines.push(log.line);
    });

    Object.keys(grouped)
      .sort()
      .forEach((evt) => {
        Object.keys(grouped[evt])
          .sort()
          .forEach((path) => {
            const d = grouped[evt][path];
            html += `
                <div class="log-item" onclick="focusEventGraph('${d.comp}', '${evt}')">
                    <div class="log-title">${evt}</div>
                    <div class="log-meta"><span>${path}</span><span class="tag">Ln ${d.lines.join(", ")}</span></div>
                </div>`;
          });
      });
    html += "</div>";
  });
  list.innerHTML = html;
}

// Similar to events, we group store logs by item and then by file for better organization
function renderStoreSidebar() {
  const list = document.getElementById("store-list");
  let html = "";
  const groupedByItem = {};

  DashboardData.storeLogs.forEach((log) => {
    if (!groupedByItem[log.item]) groupedByItem[log.item] = [];
    groupedByItem[log.item].push(log);
  });

  Object.keys(groupedByItem)
    .sort()
    .forEach((item) => {
      html += `<div class="action-group"><h3 style="color: var(--emerald-500)">STORE: ${item}</h3>`;
      groupedByItem[item].forEach((log) => {
        const color = log.action === "WRITE" ? "var(--rose-500)" : "var(--indigo-500)";
        html += `
            <div class="log-item" onclick="focusStoreGraph('store_${item}', 'comp_${log.comp}')">
                <div class="log-title"><span style="color:${color}; font-size:11px">[${log.action}]</span> ${log.comp}</div>
                <div class="log-meta"><span>${log.file}</span><span class="tag">Ln ${log.line}</span></div>
            </div>`;
      });
      html += "</div>";
    });
  list.innerHTML = html;
}

// For complexity, we simply list all components with their score and lines of code, sorted by score descending
function renderComplexitySidebar() {
  const list = document.getElementById("complexity-list");
  let html = "";
  DashboardData.complexity.forEach((item) => {
    html += `
        <div class="log-item" onclick="focusComplexity('${item.name}')">
            <div class="log-title">${item.short_name} <span class="tag">Score: ${item.stats.score}</span></div>
            <div class="log-meta"><span>${item.name}</span><span>${item.stats.loc} lines</span></div>
        </div>`;
  });
  list.innerHTML = html;
}

// INITIALIZE CHARTS
let netEvt, netStr, chartCirc, chartComp;

const theme = {
  comp: {
    bg: "#ffffff",
    border: "#cbd5e1",
    hlBg: "#f8fafc",
    hlBorder: "#94a3b8",
    shape: "box",
    radius: 6,
  },
  event: {
    bg: "#eef2ff",
    border: "#818cf8",
    hlBg: "#c7d2fe",
    hlBorder: "#6366f1",
    shape: "ellipse",
    radius: 0,
  },
  store: {
    bg: "#ecfdf5",
    border: "#34d399",
    hlBg: "#a7f3d0",
    hlBorder: "#10b981",
    shape: "box",
    radius: 24,
  },
};

// We apply consistent styling to nodes and edges based on their type and action, and configure physics for better layout
function initCharts() {
  const mapNodes = (data) =>
    data.map((n) => ({
      ...n,
      shape: theme[n.group].shape,
      borderWidth: 2,
      margin: 12,
      shapeProperties: { borderRadius: theme[n.group].radius },
      color: {
        background: theme[n.group].bg,
        border: theme[n.group].border,
        highlight: { background: theme[n.group].hlBg, border: theme[n.group].hlBorder },
      },
      font: { color: "#1e293b", face: "system-ui", size: 14 },
    }));

  const mapEdges = (data) =>
    data.map((e) => {
      let color = "#94a3b8",
        width = 1.5,
        dashes = false;
      if (e.action === "emit" || e.action === "write") {
        color = "#6366f1";
        width = 2;
      } else if (e.action === "off") {
        color = "#f43f5e";
        width = 2;
        dashes = [4, 4];
      } else if (e.action === "read") {
        dashes = true;
      }
      return {
        ...e,
        color: { color },
        width,
        dashes,
        arrows: "to",
        smooth: { type: "cubicBezier", roundness: 0.4 },
      };
    });

  // Event Network
  const nodesEvt = new vis.DataSet([
    ...mapNodes(DashboardData.events.nodes.comp),
    ...mapNodes(DashboardData.events.nodes.evt),
  ]);
  const edgesEvt = new vis.DataSet(mapEdges(DashboardData.events.edges));
  netEvt = new vis.Network(
    document.getElementById("view-events"),
    { nodes: nodesEvt, edges: edgesEvt },
    {
      layout: { hierarchical: false }, // Turn off the rigid grid
      physics: {
        solver: "forceAtlas2Based", // This physics engine is optimized for hubs
        forceAtlas2Based: {
          gravitationalConstant: -150, // Pushes nodes apart so it isn't cluttered
          centralGravity: 0.01, // Gently pulls everything to the center
          springLength: 200, // Length of the connection lines
          springConstant: 0.05,
        },
      },
    },
  );

  // Store Network
  const nodesStrDataset = new vis.DataSet([
    ...mapNodes(DashboardData.store.nodes.comp),
    ...mapNodes(DashboardData.store.nodes.store),
  ]);
  const edgesStrDataset = new vis.DataSet(mapEdges(DashboardData.store.edges));
  netStr = new vis.Network(
    document.getElementById("view-store"),
    { nodes: nodesStrDataset, edges: edgesStrDataset },
    {
      layout: { hierarchical: false }, // Turn off the rigid grid
      physics: {
        solver: "forceAtlas2Based", // This physics engine is optimized for hubs
        forceAtlas2Based: {
          gravitationalConstant: -150, // Pushes nodes apart so it isn't cluttered
          centralGravity: 0.01, // Gently pulls everything to the center
          springLength: 200, // Length of the connection lines
          springConstant: 0.05,
        },
      },
    },
  );

  // Complexity Treemap
  chartComp = echarts.init(document.getElementById("view-complexity"));
  chartComp.setOption({
    tooltip: {
      formatter: (i) =>
        !i.data.stats ? i.name : `<b>${i.data.short_name}</b><br>Score: ${i.data.stats.score}`,
    },
    visualMap: {
      type: "continuous",
      dimension: 1,
      min: 0,
      max: 20,
      inRange: { color: ["#65f6ab", "#4374fc", "#f43f5e"] },
    },
    series: [
      {
        type: "treemap",
        data: DashboardData.complexity,
        leafDepth: 1,
        label: {
          formatter: (p) => (!p.data ? p.name : `${p.data.short_name}\n(LOC: ${p.value[0]})`),
        },
      },
    ],
  });

  // Circular Dependency Graph
  chartCirc = echarts.init(document.getElementById("view-circular"));
  chartCirc.setOption({
    tooltip: {
      tooltip: {
        formatter: function (params) {
          if (params.dataType === "node") {
            const ambigStr = params.data.ambiguous
              ? '<br><span style="color:#ef4444;font-weight:bold;">⚠️ Ambiguous Naming Pattern</span>'
              : "";
            const reintStr = params.data.reintegrated
              ? '<br><span style="color:#0ea5e9;font-weight:bold;">🔄 Auto-grouped by connections</span>'
              : "";
            return `${params.name}<br/><b>${params.value}</b> connections${ambigStr}${reintStr}`;
          }
          return params.name;
        },
      },
    },
    color: [
      "#3b82f6", // 0: Content (Blue)
      "#10b981", // 1: Control (Green)
      "#f97316", // 2: Task (Orange)
      "#8b5cf6", // 3: Setting (Purple)
      "#06b6d4", // 4: Step (Cyan)
      "#ec4899", // 5: Display (Pink)
      "#14b8a6", // 6: Viewer (Teal)
      "#6366f1", // 7: Button (Indigo)
      "#eab308", // 8: JS files (Yellow)
      "#94a3b8", // 9: Other (Gray)
    ],
    legend: {
      show: true,
      bottom: 10,
      textStyle: { color: "#64748b" },
    },
    series: [
      {
        type: "graph",
        layout: "circular",

        startAngle: 90,
        clockwise: true,
        circular: { rotateLabel: true },

        categories: [
          { name: "Content" },
          { name: "Control" },
          { name: "Task" },
          { name: "Setting" },
          { name: "Step" },
          { name: "Display" },
          { name: "Viewer" },
          { name: "Button" },
          { name: "JS" },
          { name: "Other" },
        ],

        left: "15%",
        right: "15%",
        top: "10%",
        bottom: "15%",

        data: DashboardData.dependencies.nodes,
        links: DashboardData.dependencies.links,
        roam: true,

        label: {
          show: true,
          position: "right",
          color: "inherit",
          fontSize: 12,
        },
        lineStyle: { color: "source", curveness: 0.3, opacity: 0.3 },
        emphasis: { focus: "adjacency", lineStyle: { width: 4, opacity: 0.8 } },
      },
    ],
  });

  renderEventsSidebar();
  renderStoreSidebar();
  renderComplexitySidebar();
}

// UI INTERACTIONS WITH FORCED REDRAWS
window.switchTab = (id) => {
  document
    .querySelectorAll(".tab-btn, .network-container, .sidebar-panel")
    .forEach((el) => el.classList.remove("active"));
  document.getElementById("btn-" + id).classList.add("active");
  document.getElementById("view-" + id).classList.add("active");

  const side = document.getElementById("sidebar-container");
  if (id === "circular") {
    side.style.display = "none";
  } else {
    side.style.display = "flex";
    document.getElementById("sidebar-" + id).classList.add("active");
  }

  // Force redrawing of the canvas after DOM completes the display: block render
  setTimeout(() => {
    if (id === "complexity" && chartComp) chartComp.resize();
    if (id === "circular" && chartCirc) chartCirc.resize();
    if (id === "events" && netEvt) {
      netEvt.redraw();
      netEvt.fit();
    }
    if (id === "store" && netStr) {
      netStr.redraw();
      netStr.fit();
    }
  }, 100);
};

window.focusEventGraph = (c, e) => {
  switchTab("events");
  netEvt.setSelection({ nodes: [c, e] });
  netEvt.fit({ nodes: [c, e], animation: true });
};
window.focusStoreGraph = (s, c) => {
  switchTab("store");
  netStr.setSelection({ nodes: [s, c] });
  netStr.fit({ nodes: [s, c], animation: true });
};
window.focusComplexity = (name) => {
  switchTab("complexity");
  chartComp.dispatchAction({ type: "highlight", name });
  chartComp.dispatchAction({ type: "showTip", name });
};

document.addEventListener("DOMContentLoaded", initCharts);
window.addEventListener("resize", () => {
  if (chartCirc) chartCirc.resize();
  if (chartComp) chartComp.resize();
});
