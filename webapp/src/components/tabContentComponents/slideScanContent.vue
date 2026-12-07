<template>
  <actionTab
    id="smart-scan-action-tab"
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
    <div id="smart-scan-image-wrapper" class="image-fit-wrapper">
      <img
        v-if="displayImageOnRight"
        id="last-stitched-image"
        class="image-fit"
        :src="lastStitchedImage"
      />
      <streamDisplay v-else id="smart-scan-stream-display" :stream-id="setStreamId" />
    </div>
    <template #controls>
      <slideScanControls />
      <label id="smart-scan-sample-id-label" class="uk-form-label" for="smart-scan-sample-id"
        >Sample ID</label
      >
      <div id="smart-scan-sample-id-controls" class="uk-form-controls">
        <input
          id="smart-scan-sample-id"
          v-model="scan_name"
          class="uk-input uk-form-small"
          type="text"
          name="Scan Name"
        />
      </div>
      <div id="smart-scan-start-container" class="uk-margin">
        <action-button
          id="smart-scan-start-button"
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
      <div id="smart-scan-download-container" class="uk-width-1-1 uk-flex uk-flex-center">
        <div id="smart-scan-download-inner" class="uk-width-2-3">
          <download-button
            v-if="scanComplete && imageCount >= 1"
            id="smart-scan-download-zip"
            class="uk-width-1"
            :button-primary="true"
            :api-call="{
              thing: 'smart_scan',
              action: 'download_zip',
              submit_data: { scan_name: lastScanName },
            }"
            button-label="Download ZIP"
            :filename="`${lastScanName}_images.zip`"
            @click="close()"
          />
        </div>
      </div>
      <div id="smart-scan-info-headings" class="uk-margin-left info-headings">
        <h3
          v-if="scanning"
          id="smart-scan-current-scan-heading"
          class="uk-margin-left uk-flex uk-flex-middle"
        >
          <span id="smart-scan-current-scan-id">Scan ID: {{ lastScanName }}</span>
          <button
            v-if="lastScanName"
            id="smart-scan-settings-button"
            class="scan-info-button uk-margin-small-left"
            type="button"
            title="View current scan settings"
            aria-label="View current scan settings"
            @click="openScanSettingsModal"
          >
            <span class="material-symbols-outlined">info</span>
          </button>
        </h3>
        <h3 v-if="scanning" id="smart-scan-images-captured" class="uk-margin-left">
          Images captured: {{ imageCount }}
        </h3>
        <h3 v-if="scanning && scanDurationLabel" id="smart-scan-duration" class="uk-margin-left">
          Scan duration: {{ scanDurationLabel }}
        </h3>
      </div>

      <scanSettingsModal
        id="smart-scan-settings-modal"
        ref="scanSettingsModal"
        :scan-details="scanDetails"
      />
    </template>
  </actionTab>
</template>

<script>
import actionTab from "./actionTab.vue";
import slideScanControls from "./slideScanComponents/slideScanControls.vue";
import streamDisplay from "./streamContent.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";
import DownloadButton from "../labThingsComponents/downloadButton.vue";
import scanSettingsModal from "./slideScanComponents/scanSettingsModal.vue";
import { formatDuration } from "@/js_utils/formatter.mjs";
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
import { bindHardwareInputs, unbindHardwareInputs } from "@/js_utils/keyboardAndMouseControls.js";

export default {
  name: "SlideScanContent",

  components: {
    actionTab,
    slideScanControls,
    streamDisplay,
    ActionButton,
    DownloadButton,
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
      // Track and manage poll timeout
      pollTimeoutId: null,
      isUnmounted: false,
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

    scanDurationLabel() {
      if (!this.scanDetails) return null;
      return formatDuration(this.scanDetails.duration_seconds);
    },
  },

  mounted: function () {
    bindHardwareInputs(this); // Turn keys ON when connected
  },

  beforeUnmount() {
    this.isUnmounted = true;
    if (this.pollTimeoutId) {
      clearTimeout(this.pollTimeoutId);
      this.pollTimeoutId = null;
    }
    unbindHardwareInputs(this);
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
      if (this.pollTimeoutId) {
        clearTimeout(this.pollTimeoutId);
      }
      this.pollTimeoutId = setTimeout(this.pollScan, 1000);
    },
    onScanCompleted() {
      this.scanComplete = true;
    },
    closeTask() {
      this.taskId = null;
      this.taskUrl = null;
      this.lastStitchedImage = null;
      this.imageCount = null;
      this.scanPhase = null;
      this.scanComplete = false;
      this.scanDetails = null;
    },
    async pollScan() {
      if (!this.scanComplete) {
        // while the scan is running
        let scanDetails = await this.readThingProperty(
          "smart_scan",
          "latest_scan_live_details",
          true,
        );

        // Abort if the user navigated away while waiting for the server
        if (this.isUnmounted) return;

        this.scanDetails = scanDetails;
        this.lastScanName = scanDetails.name;
        let mtime = scanDetails.stitch_timestamp;
        this.imageCount = scanDetails.image_count;
        this.scanPhase = scanDetails.scan_phase;

        if (mtime !== null) {
          this.lastStitchedImage = `${this.baseUri}/smart_scan/latest_preview_stitch.jpg?t=${mtime}`;
        }

        // Capture the recursive timer
        // keep rescheduling until it's stopped
        this.pollTimeoutId = setTimeout(this.pollScan, 1000);
      }
    },
    openScanSettingsModal() {
      this.$refs.scanSettingsModal.open();
    },
  },

  tour: {
    id: "slide-scan",
    tab: "slide-scan",
    steps: [
      {
        element: "#slide-scan-tab-icon",
        title: "Slide Scan",
        description:
          "Slide Scan automates the process of imaging a larger area of your sample by collecting and stitching multiple images.",
      },
      ...(slideScanControls.tour?.steps || []),
    ],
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
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  color: inherit;
}
</style>
