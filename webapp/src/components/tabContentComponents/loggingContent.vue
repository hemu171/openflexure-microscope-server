<template>
  <div ref="loggingDisplay" class="uk-padding uk-padding-remove-top logging-content">
    <!-- Logging nav bar -->
    <nav class="logging-navbar uk-navbar-container uk-navbar-transparent" uk-navbar="mode: click">
      <!-- Left side controls -->
      <div class="uk-navbar-left uk-padding-remove-top uk-padding-remove-bottom">
        <select v-model="filterLevel" class="uk-select">
          <option v-for="level in allLevels" :key="level">{{ level }}</option>
        </select>
      </div>

      <!-- Right side buttons -->
      <div class="uk-navbar-right">
        <div class="uk-grid">
          <div>
            <button
              class="uk-button uk-button-default uk-width-1-1"
              type="button"
              data-test-id="update-btn"
              @click="updateLogs()"
            >
              Refresh Logs
            </button>
          </div>
          <div>
            <EndpointButton
              class="uk-button uk-width-1-1"
              :url="logFileURI"
              button-label="Download Log File"
              :button-primary="false"
              data-test-id="download-btn"
            />
          </div>
        </div>
      </div>
    </nav>

    <!-- Logging items -->
    <div class="uk-align-center" style="width: 90%">
      <div v-if="filteredGroups.length === 0" class="logging-entry logging-entry-empty" uk-alert>
        <div class="logging-entry-body">
          <p v-if="groups.length === 0">No log entries have been recorded yet.</p>
          <p v-else>
            No log entries found at the current filter level (<strong>{{ filterLevel }}</strong> or
            higher) — {{ groups.length }} group{{ groups.length === 1 ? "" : "s" }} hidden below
            this level.
          </p>
          <p v-if="groups.length > 0">
            You can include lower levels using the dropdown in the top left.
          </p>
        </div>
      </div>

      <!-- One card per log group - pagedGroups are filtered groups on this page -->
      <div v-for="group in pagedGroups" :key="group.key" class="logging-entry">
        <!-- Clicking anywhere in the header toggles expand/collapse -->
        <div class="logging-header" @click="toggleGroup(group)">
          <span class="log-title">{{ groupTitle(group) }}: </span>
          <span class="log-stats"
            > {{ group.total }} message{{ group.total === 1 ? "" : "s" }}</span
          >

          <!-- Error/warning/info counts, each with a "|" divider only shown when there's something to divide -->
          <span class="log-stats">
            <span v-if="errorCount(group) > 0" class="log-divider">|</span>
            <span v-if="errorCount(group) > 0" class="log-stat log-stat-error">
              <span class="material-symbols-outlined log-stat-icon">cancel</span>
              {{ errorCount(group) }} errors
            </span>

            <span v-if="group.counts.WARNING > 0" class="log-divider">|</span>
            <span v-if="group.counts.WARNING > 0" class="log-stat log-stat-warning">
              <span class="material-symbols-outlined log-stat-icon">warning</span>
              {{ group.counts.WARNING || 0 }} warnings
            </span>

            <!-- Info count always shows (no v-if), so it always gets its divider too -->
            <span class="log-divider">|</span>
            <span class="log-stat log-stat-info">
              <span class="material-symbols-outlined log-stat-icon">info</span>
              {{ infoCount(group) }} info
            </span>
          </span>

          <!-- Separate expand/collapse control. Use .stop so it doesn't also change from the header's click handler -->
          <a class="more-info" @click.stop="toggleGroup(group)">
            {{ group.expanded ? "Collapse" : "Expand" }}
            <span
              class="material-symbols-outlined chevron-icon"
              :class="{ 'chevron-open': group.expanded }"
            >
              expand_more
            </span>
          </a>
        </div>

        <!-- Only rendered when expanded, so collapsed groups don't take time rendering -->
        <div v-if="group.expanded" class="logging-body">
          <!-- Reversed so newest log line in the group shows first -->
          <div
            v-for="item in [...group.logs].reverse()"
            :key="item.sequence"
            class="logging-message-row"
          >
            <span class="log-date">{{ formatGroupTime(item.timestamp) }}</span>
            <span class="log-level" :class="levelClass(item.level)">{{ item.level }}</span>
            <span class="logging-message-text">{{ item.message }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Hidden entirely when there are no groups at all, rather than showing an empty pager -->
    <PaginateLinks
      v-if="filteredGroups.length > 0"
      :total-pages="totalPages"
      :current-page="currentPage"
      @change-page="changePage"
    />
  </div>
</template>

<script>
import axios from "axios";
import PaginateLinks from "@/components/genericComponents/paginateLinks.vue";
import EndpointButton from "../labThingsComponents/endpointButton.vue";
import { useIntersectionObserver } from "@vueuse/core";
import { useSettingsStore } from "@/stores/settings.js";
import { mapState } from "pinia";

export default {
  name: "LoggingContent",

  components: {
    PaginateLinks,
    EndpointButton,
  },

  emits: ["scrollTop"],

  data: function () {
    return {
      logs: [],
      groups: [],
      currentPage: 1,
      maxitems: 10,
      allLevels: ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
      filterLevel: "WARNING",
    };
  },

  computed: {
    ...mapState(useSettingsStore, ["baseUri"]),
    filteredGroups() {
      const cutoff = this.allLevels.indexOf(this.filterLevel);
      return this.groups.filter((g) => {
        const gLevelIndex = this.allLevels.indexOf(g.highestLevel);
        return gLevelIndex >= cutoff;
      });
    },
    logURI: function () {
      return `${this.baseUri}/log/`;
    },
    logFileURI: function () {
      return `${this.baseUri}/logfile/`;
    },
    pagedGroups: function () {
      const startIndex = (this.currentPage - 1) * this.maxitems;
      return this.filteredGroups.slice(startIndex, startIndex + this.maxitems);
    },
    totalPages: function () {
      return Math.ceil(this.filteredGroups.length / this.maxitems);
    },
  },

  watch: {
    filterLevel() {
      this.currentPage = 1;
    },
  },

  mounted() {
    useIntersectionObserver(
      this.$refs.loggingDisplay,
      ([{ isIntersecting }]) => {
        this.visibilityChanged(isIntersecting);
      },
      {
        threshold: 0.0,
      },
    );
  },

  methods: {
    // CRITICAL are counted as ERROR for summary
    errorCount(group) {
      return (group.counts.ERROR || 0) + (group.counts.CRITICAL || 0);
    },
    // DEBUG counted as INFO
    infoCount(group) {
      return (group.counts.INFO || 0) + (group.counts.DEBUG || 0);
    },
    // Get the group title as the last part of the logger supplying the message
    groupTitle(group) {
      if (!group.context) return "Log";
      const parts = group.context.split(".");
      return parts[parts.length - 1];
    },
    levelClass(level) {
      switch (level) {
        case "CRITICAL":
        case "ERROR":
          return "log-level-error";
        case "WARNING":
          return "log-level-warning";
        default:
          return "log-level-info";
      }
    },
    toggleGroup(group) {
      group.expanded = !group.expanded;
    },
    visibilityChanged(isVisible) {
      if (isVisible) {
        this.updateLogs({ collapseAll: true });
      }
    },
    // Fetches the latest logs and rebuilds the group list.
    // collapseAll: whether groups should be collapsed, or left in
    // their current state
    async updateLogs({ collapseAll = false } = {}) {
      let logs = await axios.get(this.logURI);
      this.logs = Object.values(logs.data);
      this.groups = this.groupLogs(this.logs, { collapseAll });

      // Ensure current page doesn't exceed limits after a refresh
      if (this.currentPage > this.totalPages) {
        this.currentPage = Math.max(this.totalPages, 1);
      }
    },

    // Buckets the flat log list into groups based on invocationID and order.
    // Also summarises the groups with their level
    groupLogs(logs, { collapseAll = false } = {}) {
      // Keep which groups were open before refreshing, so refreshing to see a current
      // action update doesn't close it.
      const previouslyExpanded = collapseAll
        ? new Set()
        : new Set(this.groups.filter((group) => group.expanded).map((group) => group.key));

      const groups = [];
      let currentGroup = null;
      let currentInvocationId = undefined;

      for (const log of logs) {
        const invocationId = log.invocation_id || null;
        // Start a new group whenever the invocation id changes (including no invocation id)
        if (!currentGroup || invocationId !== currentInvocationId) {
          // Logs without an invocation_id fall into their own one-off "gap"
          // group
          const key = invocationId
            ? `invocation:${invocationId}:${log.sequence}`
            : `gap:${log.sequence}`;

          currentGroup = {
            key,
            invocationId,
            context: log.logger,
            firstTimestamp: log.timestamp,
            logs: [],
            counts: { DEBUG: 0, INFO: 0, WARNING: 0, ERROR: 0, CRITICAL: 0 },
            total: 0,
            highestLevelIndex: 0,
            highestLevel: "DEBUG",
            expanded: previouslyExpanded.has(key),
          };
          groups.push(currentGroup);
          currentInvocationId = invocationId;
        }

        currentGroup.logs.push(log);
        currentGroup.counts[log.level]++;
        currentGroup.total++;

        // Track the most severe level in this group
        const idx = this.allLevels.indexOf(log.level);
        if (idx > currentGroup.highestLevelIndex) {
          currentGroup.highestLevelIndex = idx;
          currentGroup.highestLevel = log.level;
        }
      }

      // Newest group first
      return groups.sort((a, b) => b.firstTimestamp.localeCompare(a.firstTimestamp));
    },

    // Convert from Python timestamps to ones understood by Vue
    formatGroupTime(ts) {
      const d = new Date(ts.replace(",", "."));
      return d.toLocaleString();
    },

    // Ensure we can't exceed the current top page
    changePage(page) {
      if (page >= 1 && page <= this.totalPages) {
        this.currentPage = page;
      }
    },
  },
};
</script>

<style lang="less" scoped>
@import url("../../assets/less/variables.less");
// Pinched from ui-kit
@error-color: #f0506e;
@warning-color: #faa05a;
@info-color: @global-primary-background;

// Top bar holding the level filter dropdown and the refresh/download buttons
.logging-navbar {
  border-width: 0 0 1px;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);
  margin-bottom: 30px;
  height: 80px;
}

// Card wrapper for a single log group (one invocation, or one group of root logs)
.logging-entry {
  border: 1px solid rgba(180, 180, 180, 0.25);
  border-radius: 6px;
  margin-bottom: 14px;
}

// Clickable strip at the top of each group: title, counts, expand/collapse control
.logging-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 20px;
  flex-wrap: wrap;
  cursor: pointer;
  background-color: rgba(180, 180, 180, 0.2);
}

// Group name (derived from the logger path), shown on the left of the header
.log-title {
  font-weight: 700;
  font-size: 1.05rem;
}

// Row of error/warning/info counts within the header
.log-stats {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 650;
}

// "|" separators placed between the stat pills
.log-divider {
  color: @global-muted-color;
}

// Single stat pill (icon + count), e.g. "3 errors"
.log-stat {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
}

.log-stat-icon {
  font-size: 1.25rem;
  display: inline-block;
  vertical-align: middle;
}

// Expand/collapse chevron next to the "Expand"/"Collapse" link
.chevron-icon {
  font-size: 1.2rem;
  display: inline-block;
  transition: transform 0.15s ease;
  vertical-align: middle;
}

// Flips the chevron upside-down when its group is expanded
.chevron-open {
  transform: rotate(180deg);
}

// Colour coding for the three stat pills, reusing UIkit's danger/warning palette
.log-stat-error {
  color: @error-color;
}

.log-stat-warning {
  color: @warning-color;
}

.log-stat-info {
  color: @info-color;
}

// "Expand"/"Collapse" text link, pinned to the right edge of the header
.more-info {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  text-decoration: none;
  font-weight: 600;
  margin-left: auto;
  cursor: pointer;
  color: inherit;
}

// Scrollable list of individual log lines shown when a group is expanded
.logging-body {
  padding: 0 16px 16px;
  display: flex;
  flex-direction: column;
  background-color: rgba(180, 180, 180, 0.1);
  // Caps each expanded group at ~70% of the viewport height so a single
  // large group can always be collapsed
  max-height: 70vh;
  overflow-y: auto;
}

// One line of the expanded log list: timestamp, level badge, message
.logging-message-row {
  display: flex;
  align-items: baseline;
  gap: 12px;
  padding: 7px 0;
  border-bottom: 1px solid rgba(180, 180, 180, 0.25);
  font-family: monospace;
  font-size: 0.9rem;
}

// Fixed-width severity badge (DEBUG/INFO/WARNING/ERROR/CRITICAL) on each row
.log-level {
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  flex-shrink: 0;
  white-space: nowrap;
  width: 60px;
}

// Timestamp column; prevented from shrinking so long messages don't squeeze it
.log-date {
  flex-shrink: 0;
}

// Colour coding for individual log rows, matching the header stat colours
.log-level-error {
  color: @error-color;
}

.log-level-warning {
  color: @warning-color;
}

.log-level-info {
  color: @info-color;
}

// Message text: wraps on any character so long unbroken strings (e.g. paths,
// stack traces) don't overflow the row
.logging-message-text {
  white-space: break-spaces;
  overflow-wrap: anywhere;
}
</style>
