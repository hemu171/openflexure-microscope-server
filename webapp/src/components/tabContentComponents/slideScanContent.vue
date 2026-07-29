<template>
  <actionTab
    thing="smart_scan"
    action="sample_scan"
    :task-id="taskId"
    :task-url="taskUrl"
    :task-info-title="infoPaneTitle"
    :task-info-stream="displayImageOnRight"
    :cancel-label="cancelLabel"
    @finished="onScanCompleted"
    @close-task="closeTask"
    @action-started-externally="startScanning"
  >
    <!-- MainView -->
    <img
      v-if="displayImageOnRight"
      id="last-stitched-image"
      class="image-fit"
      :src="lastStitchedImage"
    />
    <streamDisplay v-else :stream-id="setStreamId" />
    <template #controls>
      <slideScanControls />
      <label class="uk-form-label" for="form-stacked-text">Sample ID</label>
      <div class="uk-form-controls">
        <input v-model="scan_name" class="uk-input uk-form-small" type="text" name="Scan Name" />
      </div>
      <div class="uk-margin">
        <action-button
          ref="smartScanButton"
          thing="smart_scan"
          action="sample_scan"
          :submit-data="{ scan_name: scan_name }"
          submit-label="Start Smart Scan"
          @task-started="startScanning"
        />
      </div>
    </template>
    <template #task-info>
      <div class="uk-width-1-1 uk-flex uk-flex-center">
        <div class="uk-width-2-3">
          <action-button
            v-if="scanComplete && imageCount >= 1"
            thing="smart_scan"
            action="download_zip"
            submit-label="Download ZIP"
            :can-terminate="false"
            :submit-data="{ scan_name: lastScanName }"
            :button-primary="true"
            @response="downloadZipFile"
            @error="modalError"
          />
        </div>
      </div>
      <div class="uk-margin-left info-headings">
        <h3 v-if="scanning" class="uk-margin-left uk-flex uk-flex-middle">
          <span>Scan ID: {{ lastScanName }}</span>
          <button
            class="uk-icon-button scan-info-button uk-margin-small-left"
            type="button"
            title="View current scan settings"
            aria-label="View current scan settings"
            @click="openScanSettingsModal"
          >
            i
          </button>
        </h3>
        <h3 v-if="scanning" class="uk-margin-left">Images captured: {{ imageCount }}</h3>
        <h3 v-if="scanning" class="uk-margin-left">Scan duration: {{ scanDurationLabel }}</h3>
      </div>

      <scanSettingsModal ref="scanSettingsModal" :scan-details="scanDetails" />
    </template>
  </actionTab>
</template>

<script>
import actionTab from "./actionTab.vue";
import slideScanControls from "./slideScanComponents/slideScanControls.vue";
import streamDisplay from "./streamContent.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";
import scanSettingsModal from "./slideScanComponents/scanSettingsModal.vue";
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
export default {
  name: "SlideScanContent",

  components: {
    actionTab,
    slideScanControls,
    streamDisplay,
    ActionButton,
    scanSettingsModal,
  },

  data() {
    return {
      lastScanName: null,
      taskId: null,
      taskUrl: null,
      lastStitchedImage: null,
      imageCount: null,
      scanPhase: null,
      scanComplete: false,
      scan_name: "",
      // This adds the parent name as value for prop streamId
      setStreamId: this.$options.name,
      // Full LiveScanDetails from the latest poll. Passed straight through to ScanSettingsModal.
      scanDetails: null,
      scanStartTime: null,
      scanDurationLabel: "00:00",
      durationInterval: null,
    };
  },

  computed: {
    ...mapState(useSettingsStore, ["baseUri"]),
    scanning() {
      return this.taskId && this.taskUrl;
    },
    displayImageOnRight() {
      return this.scanning && this.lastStitchedImage !== null;
    },
    infoPaneTitle() {
      if (!this.displayImageOnRight) return null;
      return "Live stitching preview";
    },
    cancelLabel() {
      if (!this.scanPhase) return "Cancel";
      if (this.scanPhase === "Complete") return "Cancel";
      return `Cancel ${this.scanPhase}`;
    },
  },

  beforeUnmount() {
    this.stopDurationTimer();
  },

  methods: {
    /**
     * Transition the UI into "scanning" mode and begin polling for scan updates.
     *
     * IMPORTANT:
     * This method does NOT start a scan on the server.
     *
     * The <ActionButton> component is responsible for:
     *  - initiating the scan action on the backend when the user clicks the button
     *  - detecting and resuming an already-running scan when the page loads
     *
     * As a result, this method may be invoked in two cases:
     *  1. Immediately after the user clicks "Start Smart Scan"
     *  2. Automatically on page load if <ActionButton> detects an ongoing scan
     *
     * This function only:
     *  - updates local UI state to reflect that scanning is in progress
     *  - clears any previous preview image
     *  - starts the polling loop that fetches scan progress and preview images
     */
    startScanning(id, url) {
      this.lastStitchedImage = null;
      this.lastScanName = null;
      this.imageCount = 0;
      this.scanPhase = null;
      this.taskId = id;
      this.taskUrl = url;
      this.scanComplete = false;
      this.scanDetails = null;
      this.scanStartTime = null;
      this.scanDurationLabel = "00:00";
      setTimeout(this.pollScan, 1000);
    },
    onScanCompleted() {
      this.scanComplete = true;
      // Freeze the duration readout at whatever it reached, rather than
      // continuing to tick after the scan has finished.
      this.stopDurationTimer();
    },
    closeTask() {
      this.taskId = null;
      this.taskUrl = null;
      this.lastStitchedImage = null;
      this.imageCount = null;
      this.scanPhase = null;
      this.scanComplete = false;
      this.scanDetails = null;
      this.scanStartTime = null;
      this.stopDurationTimer();
    },
    async pollScan() {
      if (!this.scanComplete) {
        // while the scan is running
        let scanDetails = await this.readThingProperty(
          "smart_scan",
          "latest_scan_live_details",
          true,
        );
        this.scanDetails = scanDetails;
        this.lastScanName = scanDetails.name;
        let mtime = scanDetails.stitch_timestamp;
        this.imageCount = scanDetails.image_count;
        this.scanPhase = scanDetails.scan_phase;

        // Establish scan start time from the server-reported value
        // Fall back to "now" in case start_time isn't present.
        if (!this.scanStartTime) {
          this.scanStartTime = scanDetails.start_time
            ? new Date(scanDetails.start_time)
            : new Date();
          this.startDurationTimer();
        }

        if (mtime !== null) {
          this.lastStitchedImage = `${this.baseUri}/smart_scan/latest_preview_stitch.jpg?t=${mtime}`;
        }

        setTimeout(this.pollScan, 1000); // keep rescheduling until it's stopped
      }
    },
    startDurationTimer() {
      this.stopDurationTimer();
      this.updateScanDuration();
      this.durationInterval = setInterval(this.updateScanDuration, 1000);
    },
    stopDurationTimer() {
      if (this.durationInterval) {
        clearInterval(this.durationInterval);
        this.durationInterval = null;
      }
    },
    updateScanDuration() {
      if (!this.scanStartTime) return;
      const elapsedMs = Date.now() - this.scanStartTime.getTime();
      const totalSeconds = Math.max(0, Math.floor(elapsedMs / 1000));
      const hours = Math.floor(totalSeconds / 3600);
      const minutes = Math.floor((totalSeconds % 3600) / 60);
      const seconds = totalSeconds % 60;
      const pad = (n) => String(n).padStart(2, "0");
      this.scanDurationLabel =
        hours > 0
          ? `${pad(hours)}:${pad(minutes)}:${pad(seconds)}`
          : `${pad(minutes)}:${pad(seconds)}`;
    },
    openScanSettingsModal() {
      this.$refs.scanSettingsModal.open();
    },
    async downloadZipFile(response) {
      const scan_name = response.input.scan_name;
      const filename = `${scan_name}_images.zip`;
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
.info-headings h3 {
  margin-top: 20px;
  margin-bottom: 5px;
}

/* If one heading follows another don't have a large top margin. */
.info-headings h3 + h3 {
  margin-top: 5px;
}

.scan-info-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
</style>
