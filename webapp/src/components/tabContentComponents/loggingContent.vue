<template>
  <div ref="loggingDisplay" class="uk-padding uk-padding-remove-top">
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
    <div class="uk-width-xxlarge uk-align-center" style="width: 90%">
      <div v-if="filteredGroups.length === 0" class="logging-entry" uk-alert>
        <div class="logging-entry-body">
          <p>
            No log entries found at the current filter level (<strong>{{ filterLevel }}</strong> or
            higher).
          </p>
          <p>You can include lower levels using the dropdown in the top left.</p>
        </div>
      </div>

      <div
        v-for="group in pagedGroups"
        :key="group.key"
        uk-alert
        class="logging-entry"
        :class="alertClass(group)"
      >
        <div class="logging-header">
          <span class="log-date">
            {{ formatGroupTime(group.firstTimestamp) }}
          </span>
          <span v-if="group.invocationId" class="log-invocation" :title="group.invocationId">
            invocation {{ group.invocationId }}
          </span>
          <span class="log-level">
            {{ groupSummary(group) }}
          </span>
        </div>
        <div class="logging-entry-body">
          <div class="logging-summary">
            {{ group.total }} log(s) — INFO {{ group.counts.INFO || 0 }}, WARNING
            {{ group.counts.WARNING || 0 }}, ERROR {{ group.counts.ERROR || 0 }}, DEBUG
            {{ group.counts.DEBUG || 0 }}, CRITICAL {{ group.counts.CRITICAL || 0 }}
          </div>
          <div class="more-info-container">
            <a v-if="!group.expanded" class="more-info" @click="group.expanded = true">
              Expand...
            </a>
            <a v-else class="more-info" @click="group.expanded = false"> Collapse... </a>
          </div>
        </div>
        <div v-if="group.expanded">
          <div v-for="item in group.logs" :key="item.sequence" class="logging-message">
            <div>
              <strong>[{{ item.level }}]</strong>
              {{ item.message }}
            </div>
          </div>
        </div>
      </div>
      <PaginateLinks
        v-if="filteredGroups.length > 0"
        :total-pages="totalPages"
        :current-page="currentPage"
        @change-page="changePage"
      />
    </div>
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
    // Choose class based on the group level
    alertClass(group) {
      switch (group.highestLevel) {
        case "CRITICAL":
        case "ERROR":
          return "uk-alert-danger";
        case "WARNING":
          return "uk-alert-warning";
        case "INFO":
          return "";
        case "DEBUG":
        default:
          return "uk-alert-primary";
      }
    },
    visibilityChanged(isVisible) {
      if (isVisible) {
        this.updateLogs({ collapseAll: true });
      }
    },
    async updateLogs() {
      let logs = await axios.get(this.logURI);
      this.logs = Object.values(logs.data);
    },

    groupLogs(logs, { collapseAll = false } = {}) {
      const previouslyExpanded = collapseAll
        ? new Set()
        : new Set(this.groups.filter((group) => group.expanded).map((group) => group.key));

      const groups = [];
      let currentGroup = null;
      let currentInvocationId = undefined;

      for (const log of logs) {
        const invocationId = log.invocationId || null;

        if (!currentGroup || invocationId !== currentInvocationId) {
          const key = invocationId ? `invocation:${invocationId}` : `gap:${log.sequence}`;

          currentGroup = {
            key,
            invocationId,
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

        const idx = this.allLevels.indexOf(log.level);
        if (idx > currentGroup.highestLevelIndex) {
          currentGroup.highestLevelIndex = idx;
          currentGroup.highestLevel = log.level;
        }
      }

      return groups.sort((a, b) => b.firstTimestamp.localeCompare(a.firstTimestamp));
    },

    formatGroupTime(ts) {
      const d = new Date(ts.replace(",", "."));
      return d.toLocaleString();
    },

    groupSummary(group) {
      return group.highestLevel;
    },

    changePage(page) {
      if (page >= 1 && page <= this.totalPages) {
        this.currentPage = page;
      }
    },
  },
};
</script>

<style lang="less" scoped>
// Pinched from ui-kit
@info-bg-color: #d5d5d5;
@warning-color: #faa05a;
@warning-bg-color: #fff6ee;
@error-color: #f0506e;
@error-bg-color: #fef4f6;

.logging-navbar {
  border-width: 0 0 1px;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);
  margin-bottom: 30px;
  height: 80px;
}

.logging-entry {
  white-space: break-spaces;
  padding: 0;
  overflow: hidden;
}

.logging-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  padding: 6px 12px;
  background: darken(@info-bg-color, 15%);
}

.uk-light .logging-header {
  background: darken(@info-bg-color, 35%);
  color: lighten(@info-bg-color, 35%);
}

.uk-alert-warning .logging-header {
  background: darken(@warning-bg-color, 15%);
  color: darken(@warning-color, 15%);
}

.uk-alert-danger .logging-header {
  background: darken(@error-bg-color, 15%);
  color: darken(@error-color, 15%);
}

.uk-light .uk-alert-warning .logging-header {
  background: desaturate(darken(@warning-color, 15%), 10%);
  color: darken(@warning-bg-color, 5%);
}

.uk-light .uk-alert-danger .logging-header {
  background: desaturate(darken(@error-color, 10%), 10%);
  color: darken(@error-bg-color, 5%);
}

.logging-entry-body {
  padding: 15px 29px 15px 15px;
}

.logging-summary {
  font-weight: 500;
}

.logging-message {
  font-family: monospace;
  margin-left: 15px;
  padding: 2px 0;
  overflow-wrap: anywhere; // break long strings if necessary
}

.logging-message::-webkit-scrollbar {
  width: 8px;
}

.logging-message::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 6px;
}

.more-info-container {
  display: flex;
}

.more-info {
  color: inherit;
  text-decoration: underline;
  margin-left: auto;
}
</style>
