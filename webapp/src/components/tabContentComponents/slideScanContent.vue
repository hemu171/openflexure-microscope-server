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

      <!-- Scan settings modal -->
      <div id="scan-settings-modal" uk-modal>
        <div class="uk-modal-dialog uk-modal-body modal-settings">
          <button class="uk-modal-close-default" type="button" uk-close></button>
          <h2 class="uk-modal-title uk-margin-small-bottom">Current Scan Settings</h2>

          <p
            v-if="scanDetails && scanDetails.workflow"
            class="uk-text-meta uk-margin-remove-top uk-margin-bottom"
          >
            Workflow: <strong>{{ scanDetails.workflow }}</strong>
          </p>

          <div v-if="formattedSettings" class="settings-grid">
            <section
              v-for="(group, groupKey) in formattedSettings"
              :key="groupKey"
              class="settings-card"
            >
              <h4 class="card-title">{{ group.title }}</h4>
              <dl class="settings-list">
                <div v-for="(val, label) in group.items" :key="label" class="settings-item">
                  <dt>{{ label }}</dt>
                  <dd>{{ val }}</dd>
                </div>
              </dl>
            </section>
          </div>

          <p v-else class="uk-text-muted uk-margin-top">Scan settings aren't available yet.</p>
        </div>
      </div>
    </template>
  </actionTab>
</template>

<script>
import UIkit from "uikit";
import actionTab from "./actionTab.vue";
import slideScanControls from "./slideScanComponents/slideScanControls.vue";
import streamDisplay from "./streamContent.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
export default {
  name: "SlideScanContent",

  components: {
    actionTab,
    slideScanControls,
    streamDisplay,
    ActionButton,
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
    /*
     Groups and formats settings dictionaries and strings
     */
    formattedSettings() {
      if (!this.scanDetails) return null;

      const parseValue = (val) => {
        if (Array.isArray(val)) return val.join(" x ");
        if (typeof val === "boolean") return val ? "Yes" : "No";
        if (val === null || val === undefined) return "—";
        return val;
      };

      const formatKey = (key) =>
        key
          .split("_")
          .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
          .join(" ");

      const sections = {};

      // Parse `settings` (General + nested param objects)
      if (this.scanDetails.settings) {
        const general = {};
        const nested = {};

        Object.entries(this.scanDetails.settings).forEach(([k, v]) => {
          if (v !== null && typeof v === "object" && !Array.isArray(v)) {
            nested[k] = v;
          } else {
            general[formatKey(k)] = parseValue(v);
          }
        });

        if (Object.keys(general).length) {
          sections.general = { title: "General Settings", items: general };
        }

        Object.entries(nested).forEach(([subKey, subObj]) => {
          const items = {};
          Object.entries(subObj).forEach(([k, v]) => {
            items[formatKey(k)] = parseValue(v);
          });
          sections[subKey] = { title: formatKey(subKey), items };
        });
      }

      // Parse `stitching_settings` & `save_resolution`
      const output = {};
      if (this.scanDetails.stitching_settings) {
        Object.entries(this.scanDetails.stitching_settings).forEach(([k, v]) => {
          output[`Stitching ${formatKey(k)}`] = parseValue(v);
        });
      }
      if (this.scanDetails.save_resolution) {
        output["Save Resolution"] = parseValue(this.scanDetails.save_resolution) + " px";
      }

      if (Object.keys(output).length) {
        sections.output = { title: "Output & Stitching", items: output };
      }

      return Object.keys(sections).length ? sections : null;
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
      UIkit.modal("#scan-settings-modal").show();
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

/* Modal and Settings Card Layout */
.modal-settings {
  max-width: 650px;
  max-height: 90%;
}

.settings-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-height: 60vh;
  overflow-y: auto;
  padding-right: 4px;
}

.settings-card {
  background: #f8f9fa;
  border: 1px solid #e5e5e5;
  border-radius: 6px;
  padding: 8px 16px;
}

.card-title {
  font-size: 0.9rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #666;
  margin: 0 0 10px;
  border-bottom: 1px solid #e5e5e5;
  padding-bottom: 4px;
}

.settings-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px 16px;
  margin: 0;
}

.settings-item {
  display: flex;
  justify-content: space-between;
  font-size: 0.9rem;
  line-height: 1.4;
}

.settings-item dt {
  color: #555;
}

.settings-item dd {
  margin-left: 8px;
  font-weight: 600;
  color: #111;
  text-align: right;
  white-space: break-spaces;
}
</style>
