<template>
  <!-- Grid managing tab content -->
  <div id="settings-grid" uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div id="settings-navigation" class="settings-nav">
      <ul id="settings-navigation-list" class="uk-nav uk-nav-default">
        <li id="application-settings-header" class="uk-nav-header">Application Settings</li>
        <li v-for="item in appTabs" :key="'setting-' + item.id + '-tab-icon'">
          <tabIcon
            :id="'setting-' + item.id + '-tab-icon'"
            :tab-i-d="item.id"
            :show-title="false"
            :show-tooltip="false"
            :require-connection="item.requireConnection"
            :current-tab="currentTab"
            @set-tab="setTab"
          >
            {{ item.title }}
          </tabIcon>
        </li>
        <li id="microscope-settings-header" class="uk-nav-header">Microscope Settings</li>
        <li id="calibration-wizard-list-item">
          <button
            id="launch-calibration-wizard"
            type="button"
            class="uk-button uk-button-default uk-width-1-1"
            @click="$emit('startCalModal')"
          >
            Launch Calibration Wizard
          </button>
          <tourControl />
        </li>
        <li v-for="item in calibrationTabs" :key="'setting-' + item.id + '-tab-icon'">
          <tabIcon
            :id="'setting-' + item.id + '-tab-icon'"
            :tab-i-d="item.id"
            :show-title="false"
            :show-tooltip="false"
            :require-connection="item.requireConnection"
            :current-tab="currentTab"
            @set-tab="setTab"
          >
            {{ item.title }}
          </tabIcon>
        </li>
      </ul>
    </div>
    <div id="settings-view" class="view-component uk-width-expand uk-padding-small">
      <tabContent
        v-if="activeTab"
        :id="'setting-' + currentTab + '-tab-content'"
        :tab-i-d="currentTab"
        :require-connection="activeTab.requireConnection"
        :current-tab="currentTab"
      >
        <router-view />
      </tabContent>
    </div>
  </div>
</template>

<script>
// Import generic components
import tabIcon from "../genericComponents/tabIcon.vue";
import tabContent from "../genericComponents/tabContent.vue";
import tourControl from "@/components/tourComponents/tourControl.vue";
import cameraSettings from "./settingsComponents/cameraSettings.vue";
import stageSettings from "./settingsComponents/stageSettings.vue";
import CSMSettings from "./settingsComponents/CSMSettings.vue";

// Export main app
export default {
  name: "SettingsContent",

  components: {
    tabIcon,
    tabContent,
    tourControl,
  },

  emits: ["startCalModal"],

  data: function () {
    return {
      coreAppTabs: [
        {
          id: "display",
          title: "Display",
          requireConnection: false,
          requiredThings: [],
        },
        {
          id: "stage-control",
          title: "Stage Control Preferences",
          requireConnection: false,
          requiredThings: ["stage"],
        },
      ],
      coreCalibrationTabs: [
        {
          id: "camera",
          title: "Camera",
          requireConnection: true,
          requiredThings: [],
        },
        {
          id: "stage",
          title: "Stage",
          requireConnection: true,
          requiredThings: ["stage"],
        },
        {
          id: "mapping",
          title: "Camera to Stage Mapping",
          requireConnection: true,
          requiredThings: ["camera_stage_mapping"],
        },
      ],
    };
  },

  computed: {
    currentTab() {
      const childPath = this.$route.matched[1]?.path;
      return childPath ? childPath.split("/").pop() : "display";
    },
    allTabs() {
      return [...this.appTabs, ...this.calibrationTabs];
    },
    activeTab() {
      return this.allTabs.find((tab) => tab.id === this.currentTab) || null;
    },
    appTabs() {
      // Filter core app tabs based on available Things.
      return this.coreAppTabs.filter((tab) => {
        if (!tab.requiredThings || tab.requiredThings.length === 0) return true;
        return tab.requiredThings.every((thing) => this.thingAvailable(thing));
      });
    },
    calibrationTabs() {
      // Filter core calibration tabs based on available Things.
      return this.coreCalibrationTabs.filter((tab) => {
        if (!tab.requiredThings || tab.requiredThings.length === 0) return true;
        return tab.requiredThings.every((thing) => this.thingAvailable(thing));
      });
    },
  },

  watch: {
    $route: {
      handler() {
        this.validateRoute();
      },
      immediate: true,
    },
    allTabs() {
      this.validateRoute();
    },
  },

  methods: {
    validateRoute() {
      // Ignore route changes when navigating away from /settings
      if (this.$route.matched[0]?.path !== "/settings") {
        return;
      }
      if (
        this.currentTab !== "display" &&
        !this.allTabs.some((tab) => tab.id === this.currentTab)
      ) {
        this.$router.replace("/settings/display");
      }
    },
    setTab: function (event, tab) {
      event?.preventDefault();
      if (this.currentTab !== tab) {
        this.$router.push(`/settings/${tab}`);
      }
    },
  },

  tour: {
    id: "settings",
    tab: "settings",
    steps: [
      {
        element: "#settings-tab-icon",
        title: "Settings",
        description:
          "The Settings tab contains application preferences and microscope configuration and calibration options.",
      },
      {
        element: "#launch-calibration-wizard",
        title: "Calibration wizard",
        description:
          "Use the Calibration Wizard to calibrate your microscope.<br><br>Calibration helps ensure that the camera, stage and background are configured correctly.",
      },
      ...(cameraSettings.tour?.steps || []).map((step) => ({
        ...step,
        data: {
          ...step.data,
          innerTab: "camera",
        },
      })),
      ...(stageSettings.tour?.steps || []).map((step) => ({
        ...step,
        data: {
          ...step.data,
          innerTab: "stage",
        },
      })),
      ...(CSMSettings.tour?.steps || []).map((step) => ({
        ...step,
        data: {
          ...step.data,
          innerTab: "mapping",
        },
      })),
    ],
  },
};
</script>

<style lang="less" scoped>
// Custom UIkit CSS modifications
@import url("../../assets/less/variables.less");

.settings-nav {
  overflow: hidden auto;
  width: 250px;
  padding: 10px;
  background-color: rgba(180, 180, 180, 0.03);
  border-width: 0 1px 0 0;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);
}

.settings-nav li > a {
  padding-left: 6px !important;
  border-radius: @button-border-radius;
}
</style>
