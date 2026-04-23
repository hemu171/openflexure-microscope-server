// This file is responsible for rendering the dashboard UI, populating sidebars,
// and initializing charts based on the pre-processed data in DashboardData.
// author: Kny5 (antonio.anaya@kny5.work)
// project: The Open Flexure Microscope (https://openflexure.org/)

/* eslint-env browser */
/* global DashboardData, vis, echarts, switchTab, marked */

// POPULATE SIDEBARS
function renderEventsSidebar() {
  const list = document.getElementById("events-list");

  let html = `
    <div class="view-legend">
        <h4>Graph Key</h4>
        <div class="legend-grid">
            <div class="legend-item"><span class="legend-node node-comp"></span> Component</div>
            <div class="legend-item"><span class="legend-line line-write"></span> Emit (Fire)</div>
            <div class="legend-item"><span class="legend-node node-event"></span> Event</div>
            <div class="legend-item"><span class="legend-line line-on"></span> On (Listen)</div>
            <div></div>
            <div class="legend-item"><span class="legend-line line-off"></span> Off (Remove)</div>
        </div>
    </div>`;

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

  let html = `
    <div class="view-legend">
        <h4>Graph Key</h4>
        <div class="legend-grid">
            <div class="legend-item"><span class="legend-node node-comp"></span> Component</div>
            <div class="legend-item"><span class="legend-line line-write"></span> Write / Commit</div>
            <div class="legend-item"><span class="legend-node node-store"></span> State / Getter</div>
            <div class="legend-item"><span class="legend-line line-read"></span> Read State</div>
        </div>
    </div>`;

  ["write", "read"].forEach((action) => {
    const filteredLogs = DashboardData.storeLogs.filter(
      (log) => log.action.toLowerCase() === action,
    );

    if (filteredLogs.length === 0) return;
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
      id: n.id || n.name,
      label: n.label || n.name,
      shape: theme[n.group].shape,
      borderWidth: 2,
      margin: 12,
      shapeProperties: { borderRadius: theme[n.group].radius },
      widthConstraint: { maximum: 180 },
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

    graphic: {
      elements: [
        {
          type: "group",
          left: 20,
          top: 20,
          children: [
            // Background Box
            {
              type: "rect",
              z: 100,
              shape: { width: 230, height: 145, r: 6 },
              style: { fill: "rgba(248, 250, 252, 0.95)", stroke: "#e2e8f0", lineWidth: 1 },
            },
            // Title
            {
              type: "text",
              z: 101,
              left: 15,
              top: 15,
              style: { text: "GRAPH KEY", font: "bold 11px sans-serif", fill: "#94a3b8" },
            },
            // Row 1
            {
              type: "circle",
              z: 101,
              left: 20,
              top: 44,
              shape: { r: 5 },
              style: { fill: "#fff", stroke: "#94a3b8", lineWidth: 2 },
            },
            {
              type: "text",
              z: 101,
              left: 40,
              top: 40,
              style: {
                text: "Vue Component\n(Size = Connection Volume)",
                font: "11px sans-serif",
                fill: "#475569",
              },
            },

            // Row 2
            {
              type: "rect",
              z: 101,
              left: 17,
              top: 81,
              shape: { width: 16, height: 2 },
              style: { fill: "#cbd5e1" },
            },
            {
              type: "text",
              z: 101,
              left: 40,
              top: 76,
              style: { text: "Import / Dependency Link", font: "11px sans-serif", fill: "#475569" },
            },

            // Row 3
            {
              type: "text",
              z: 101,
              left: 18,
              top: 96,
              style: { text: "⚠️", font: "11px sans-serif" },
            },
            {
              type: "text",
              z: 101,
              left: 40,
              top: 96,
              style: { text: "Ambiguous name", font: "11px sans-serif", fill: "#475569" },
            },

            // Row 4
            {
              type: "text",
              z: 101,
              left: 18,
              top: 116,
              style: { text: "🔄", font: "11px sans-serif" },
            },
            {
              type: "text",
              z: 101,
              left: 40,
              top: 116,
              style: {
                text: "Auto-grouped by connections",
                font: "11px sans-serif",
                fill: "#475569",
              },
            },
          ],
        },
      ],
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

        data: DashboardData.dependencies.nodes.map((node) => {
          const catNames = [
            "Content",
            "Control",
            "Task",
            "Setting",
            "Step",
            "Display",
            "Viewer",
            "Button",
            "JS",
            "Other",
          ];
          return {
            ...node,
            category: catNames[node.category],
          };
        }),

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
  // Remove active state from everything
  document
    .querySelectorAll(".tab-btn, .network-container, .sidebar-panel")
    .forEach((el) => el.classList.remove("active"));

  // Add active state to the clicked button and view
  const btn = document.getElementById("btn-" + id);
  if (btn) btn.classList.add("active");

  const view = document.getElementById("view-" + id);
  if (view) view.classList.add("active");

  // Handle Sidebar Visibility
  const side = document.getElementById("sidebar-container");

  // Hide the sidebar for the Circular graph AND the new Docs view
  if (id === "circular" || id === "docs") {
    side.style.display = "none";
  } else {
    // Show the sidebar for Events, Store, and Complexity
    side.style.display = "flex";
    const sidebarPanel = document.getElementById("sidebar-" + id);
    if (sidebarPanel) sidebarPanel.classList.add("active");
  }

  // Force redrawing of the canvases after CSS animation/display block finishes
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

window.focusEventGraph = (compName, evtName) => {
  switchTab("events", true); // Pass true to stop auto-fitting

  setTimeout(() => {
    // Get a list of every single valid ID currently drawn on the canvas
    const validIds = Object.keys(netEvt.getPositions());

    // Check if the backend used the raw name or added a prefix
    const cId = validIds.includes(compName)
      ? compName
      : validIds.includes(`comp_${compName}`)
        ? `comp_${compName}`
        : null;
    const eId = validIds.includes(evtName)
      ? evtName
      : validIds.includes(`evt_${evtName}`)
        ? `evt_${evtName}`
        : null;

    // Filter out any nulls so Vis.js never receives a bad ID
    const targetNodes = [cId, eId].filter(Boolean);

    if (targetNodes.length > 0) {
      netEvt.setSelection({ nodes: targetNodes });
      netEvt.fit({
        nodes: targetNodes,
        animation: { duration: 800, easingFunction: "easeInOutQuad" },
      });
    } else {
      console.warn("Could not locate nodes in Event graph:", compName, evtName);
    }
  }, 150);
};

window.focusStoreGraph = (storeName, compName) => {
  switchTab("store", true);

  setTimeout(() => {
    // Get a list of every single valid ID currently drawn on the canvas
    const validIds = Object.keys(netStr.getPositions());

    // Safely check for raw vs prefixed names
    const sId = validIds.includes(storeName)
      ? storeName
      : validIds.includes(`store_${storeName}`)
        ? `store_${storeName}`
        : null;
    const cId = validIds.includes(compName)
      ? compName
      : validIds.includes(`comp_${compName}`)
        ? `comp_${compName}`
        : null;

    // Filter out bad IDs to prevent the animation crash
    const targetNodes = [sId, cId].filter(Boolean);

    if (targetNodes.length > 0) {
      netStr.setSelection({ nodes: targetNodes });
      netStr.fit({
        nodes: targetNodes,
        animation: { duration: 800, easingFunction: "easeInOutQuad" },
      });
    } else {
      console.warn("Could not locate nodes in Store graph:", storeName, compName);
    }
  }, 150);
};
window.focusComplexity = (name) => {
  switchTab("complexity", true);

  setTimeout(() => {
    // ECharts can natively target by name instead of dataIndex
    chartComp.dispatchAction({ type: "highlight", seriesIndex: 0, name: name });
    chartComp.dispatchAction({ type: "showTip", seriesIndex: 0, name: name });
  }, 150);
};

document.addEventListener("DOMContentLoaded", initCharts);
window.addEventListener("resize", () => {
  if (chartCirc) chartCirc.resize();
  if (chartComp) chartComp.resize();
});

// MARKDOWN DOCUMENTATION RENDERER
document.addEventListener("DOMContentLoaded", () => {
  const markdownContainer = document.getElementById("markdown-content");
  if (markdownContainer) {
    const mdText = window.DashboardData.documentation || "# No docs provided";
    markdownContainer.innerHTML = marked.parse(mdText);
  }

  switchTab("docs");
});
