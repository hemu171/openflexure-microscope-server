<template>
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div class="control-component uk-padding-small">
      <!-- SETTINGS VIEW -->
      <div v-show="!running" ref="timelapseView" class="uk-padding-small">
        <h4 class="workflow-name">{{ displayName }}</h4>
        <p class="workflow-blurb">{{ blurb }}</p>

        <ul uk-accordion="multiple: true">
          <li class="uk-open">
            <a class="uk-accordion-title" href="#">Time-Lapse Settings</a>
            <div class="uk-accordion-content">
              <div
                v-for="(setting, index) in settingsUI"
                :key="'timelapse_setting_' + index"
                class="uk-margin"
              >
                <server-specified-property-control :property-data="setting" />
              </div>
            </div>
          </li>
        </ul>

        <label class="uk-form-label">Experiment ID</label>
        <div class="uk-form-controls">
          <input
            v-model="experimentName"
            class="uk-input uk-form-small"
            type="text"
          />
        </div>

        <div class="uk-margin">
          <action-button
            ref="timelapseButton"
            thing="timelapse"
            action="run_timelapse"
            :submit-data="{ experiment_name: experimentName }"
            submit-label="Start Time-Lapse"
            :can-terminate="true"
            @task-started="startRunning"
            @update:task-status="taskStatus = $event"
            @update:progress="progress = $event"
            @update:log="log = $event"
          />
        </div>
      </div>

      <!-- RUNNING VIEW -->
      <div v-show="running">
        <action-log-display id="log-display" :log="log" :task-status="taskStatus" />
        <action-progress-bar :progress="progress" :task-status="taskStatus" />

        <button
          v-if="cancellable"
          type="button"
          class="uk-button uk-button-danger uk-width-1-1"
          @click="$refs.timelapseButton.terminateTask()"
        >
          Cancel
        </button>
        <div v-if="!cancellable" class="uk-margin uk-grid-small uk-child-width-expand" uk-grid>
        <button
            type="button"
            class="uk-button"
            @click="
              running = false;
              lasttimelapseName = null;
            "
          >
            Close
          </button>
        <action-button
            thing="timelapse"
            action="download_zip"
            submit-label="Download ZIP"
            :can-terminate="false"
            :submit-data="{ timelapse_name: lasttimelapseName }"
            :button-primary="true"
            @response="downloadZipFile"
            @error="modalError"
          />
          </div>
      </div>

      <h3 v-if="running">Experiment ID: {{ lasttimelapseName }}</h3>
    </div>

    <!-- RIGHT SIDE LIVE VIEW -->
    <div class="view-image uk-width-expand uk-height-1-1">
      <streamDisplay />
    </div>
  </div>
</template>

<script>
import streamDisplay from "./streamContent.vue";
import ServerSpecifiedPropertyControl from "../labThingsComponents/serverSpecifiedPropertyControl.vue";
import actionLogDisplay from "../labThingsComponents/actionLogDisplay.vue";
import actionProgressBar from "../labThingsComponents/actionProgressBar.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";
import { useIntersectionObserver } from "@vueuse/core";

export default {
  name: "TimeLapseContent",

  components: {
    streamDisplay,
    ServerSpecifiedPropertyControl,
    actionLogDisplay,
    actionProgressBar,
    ActionButton,
  },

  data() {
    return {
      lasttimelapseName: null,
      running: false,
      taskStatus: "pending",
      progress: null,
      log: [],
      experimentName: "",
      settingsUI: [],
      displayName: "",
      blurb: "",
    };
  },

  computed: {
    cancellable() {
      return this.taskStatus === "running" || this.taskStatus === "pending";
    },
  },

  async created() {
    await this.readSettings();
  },

  mounted() {
    useIntersectionObserver(
      this.$refs.timelapseView,
      ([{ isIntersecting }]) => {
        if (isIntersecting) this.readSettings();
      },
      { threshold: 0.0 },
    );
  },

  methods: {
    async readSettings() {
      this.settingsUI =
        (await this.readThingProperty("timelapse", "settings_ui", true)) || [];

      this.displayName = await this.readThingProperty(
        "timelapse",
        "display_name",
        true,
      );

      this.blurb = await this.readThingProperty(
        "timelapse",
        "ui_blurb",
        true,
      );
    },

    startRunning() {
      this.running = true;
      setTimeout(this.polltimelapse, 1000);
    },
    async polltimelapse() {
      if (this.cancellable) {
        this.lasttimelapseName = await this.readThingProperty("timelapse", "latest_name", true);
        setTimeout(this.polltimelapse, 1000); // keep rescheduling until it's stopped
      }
    },
    async downloadZipFile(response) {
      const timelapse_name = response.input.timelapse_name;
      const filename = `${timelapse_name}_images.zip`;
      const url = response.output.href;
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
    },
  },
};
</script>

<style scoped>
#log-display {
  height: 20em;
}

.control-component {
  width: 33%;
}

.workflow-name {
  margin-bottom: 0.5rem;
}

.workflow-blurb {
  color: #a2a2a2;
}
</style>