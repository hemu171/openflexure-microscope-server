<template>
  <!-- Workflow Selection Dropdown -->
  <div id="slide-scan-workflow-controls" ref="slideScanControls" class="uk-margin">
    <label class="uk-form-label" for="slide-scan-workflow-select">Workflow</label>

    <select
      id="slide-scan-workflow-select"
      class="uk-select uk-form-small"
      :value="workflowName"
      @change="setWorkflow($event.target.value)"
    >
      <option v-for="(label, name) in workflowOptions" :key="name" :value="name">
        {{ label }}
      </option>
    </select>
  </div>

  <div id="slide-scan-settings">
    <server-specified-interface
      id="slide-scan-workflow-settings"
      :elements="workflowSettings"
      @request-update="readSettings"
    />
    <ul id="slide-scan-accordion" uk-accordion="multiple: true">
      <li class="uk-open">
        <a
          id="slide-scan-stitching-settings-toggle"
          class="uk-accordion-title"
          :class="{ 'ofm-highlighted-title': stitchingSettingsChanged }"
          href="#"
          >Stitching Settings</a
        >
        <div id="slide-scan-stitching-settings" class="uk-accordion-content">
          <div class="uk-margin">
            <propertyControl
              id="slide-scan-stitch-automatically"
              thing-name="smart_scan"
              property-name="stitch_automatically"
              label="Automatically Stitch Images Together"
              @changed="propertyChanged('stitch_automatically', $event)"
            />
          </div>
          <div class="uk-margin">
            <propertyControl
              v-if="thingAvailable('smart_scan')"
              id="slide-scan-stitch-tiff"
              thing-name="smart_scan"
              property-name="stitch_tiff"
              label="When Stitching, Produce a Pyramidal TIFF"
              @changed="propertyChanged('stitch_tiff', $event)"
            />
          </div>
        </div>
      </li>
    </ul>
  </div>
</template>

<script>
import propertyControl from "@/components/labThingsComponents/propertyControl.vue";
import ServerSpecifiedInterface from "@/components/labThingsComponents/serverSpecifiedInterface.vue";
import { useIntersectionObserver } from "@vueuse/core";

export default {
  name: "SlideScanControls",

  components: {
    propertyControl,
    ServerSpecifiedInterface,
  },

  data() {
    return {
      workflowName: undefined,
      workflowSettings: [],
      workflowOptions: [],
      workflowReady: false,
      stitchingChangedProperties: {},
    };
  },

  computed: {
    stitchingSettingsChanged() {
      return Object.values(this.stitchingChangedProperties).some(Boolean);
    },
  },

  async created() {
    this.readSettings();
    this.workflowOptions = await this.readThingProperty(
      "smart_scan",
      "workflow_display_names",
      true,
    );
  },

  mounted() {
    // sets visibilityChanged to true or false, which can then update settings if needed
    useIntersectionObserver(
      this.$refs.slideScanControls,
      ([{ isIntersecting }]) => {
        this.visibilityChanged(isIntersecting);
      },
      {
        threshold: 0.0,
      },
    );
  },

  methods: {
    visibilityChanged(isVisible) {
      if (isVisible) {
        this.readSettings();
      }
    },
    propertyChanged(key, changed) {
      this.stitchingChangedProperties[key] = changed;
    },
    async readSettings() {
      this.workflowName = await this.readThingProperty("smart_scan", "workflow_name");

      if (!this.workflowName) {
        console.warn("Could not read workflow_name, using default");
        this.workflowName = "histo_scan_workflow";
      }

      if (this.workflowName) {
        this.workflowReady = await this.readThingProperty(this.workflowName, "ready", true);
        this.workflowSettings =
          (await this.getThingEndpoint(this.workflowName, "settings_ui")) || [];
      }
    },
    async setWorkflow(name) {
      try {
        this.workflowName = name;

        await this.writeThingProperty("smart_scan", "workflow_name", name);

        // refresh  UI
        await this.readSettings();
      } catch (err) {
        this.modalError(err);

        // revert if server rejected
        this.workflowName = await this.readThingProperty("smart_scan", "workflow_name", true);
      }
    },
  },

  tour: {
    id: "slide-scan-controls",
    steps: [
      {
        element: "#slide-scan-workflow-controls",
        title: "Choose a scanning workflow",
        description:
          "Choose the scanning workflow you want to use.<br><br>Different workflows can provide different ways of detecting and imaging your sample.",
      },
      {
        element: "#slide-scan-settings",
        title: "Scan and stitching settings",
        description:
          "Configure the workflow settings and choose whether images should be stitched automatically.<br><br>You can also choose whether stitching produces a pyramidal TIFF.",
      },
      {
        element: "#slide-scan-tab-content .control-component",
        title: "Start your scan",
        description:
          "Enter a sample ID and select Start Smart Scan.<br><br>You can monitor progress, cancel a running scan when possible, and download the resulting images as a ZIP file.",
      },
    ],
  },
};
</script>

<style lang="less"></style>
