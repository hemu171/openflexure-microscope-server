<template>
  <div id="scan-settings-modal" ref="modalEl" uk-modal>
    <div id="scan-settings-modal-dialog" class="uk-modal-dialog uk-modal-body modal-settings">
      <button
        id="scan-settings-modal-close"
        class="uk-modal-close-default"
        type="button"
        uk-close
      ></button>
      <h2 id="scan-settings-modal-title" class="uk-modal-title uk-margin-small-bottom">
        Current Scan Settings
      </h2>

      <p
        v-if="scanDetails && scanDetails.workflow"
        id="scan-settings-workflow"
        class="uk-text-meta uk-margin-remove-top uk-margin-bottom"
      >
        Workflow: <strong>{{ scanDetails.workflow }}</strong>
      </p>

      <div v-if="formattedSettings" class="settings-grid">
        <section
          v-for="(group, groupKey) in formattedSettings"
          :id="`scan-settings-group-${groupKey}`"
          :key="groupKey"
          class="settings-card"
        >
          <h4 :id="`scan-settings-group-title-${groupKey}`" class="card-title">
            {{ group.title }}
          </h4>
          <dl class="settings-list">
            <div v-for="(val, label) in group.items" :key="label" class="settings-item">
              <dt>{{ label }}</dt>
              <dd>{{ val }}</dd>
            </div>
          </dl>
        </section>
      </div>

      <p v-else id="scan-settings-unavailable" class="uk-text-muted uk-margin-top">
        Scan settings aren't available yet.
      </p>
    </div>
  </div>
</template>

<script>
import UIkit from "uikit";
import { formatInfoValue, formatKey, flattenGroup } from "@/js_utils/formatter.mjs";

export default {
  name: "ScanSettingsModal",

  props: {
    scanDetails: {
      type: Object,
      default: null,
    },
  },

  computed: {
    /**
     * Returns the scan settings grouped and formatted for display.
     */
    formattedSettings() {
      return this.formatScanSettings(this.scanDetails);
    },
  },

  methods: {
    open() {
      UIkit.modal(this.$refs.modalEl).show();
    },

    close() {
      UIkit.modal(this.$refs.modalEl).hide();
    },
    /**
     * Convert raw scan settings into grouped display sections.
     *
     * The scan returns settings in a few places:
     * - `settings`: general scan parameters
     * - `stitching_settings`: stitching/output settings
     * - `save_resolution`: resolution of captured images
     *
     * These are normalised into sections containing a title and display rows.
     */
    formatScanSettings(scanDetails) {
      if (!scanDetails) return null;

      // Link all sections together.
      const sections = {
        ...this.formatGeneralSettings(scanDetails.settings),
        ...this.formatOutputSettings(scanDetails),
      };

      // Avoid rendering an empty settings panel when no data was available.
      return Object.keys(sections).length ? sections : null;
    },

    /**
     * Format the general scan settings section.
     *
     * Simple values become normal key/value rows. Nested objects are kept separate
     * and flattened later so their parent context is preserved in the label.
     */
    formatGeneralSettings(settings) {
      if (!settings) return {};

      const general = {};
      const nested = {};

      Object.entries(settings).forEach(([key, value]) => {
        const isObject = value !== null && typeof value === "object" && !Array.isArray(value);

        if (isObject) {
          nested[key] = value;
        } else {
          general[formatKey(key)] = formatInfoValue(value);
        }
      });

      const sections = {};

      if (Object.keys(general).length) {
        sections.general = {
          title: "General Settings",
          items: general,
        };
      }

      Object.entries(nested).forEach(([key, value]) => {
        sections[key] = {
          title: formatKey(key),
          items: flattenGroup(value),
        };
      });

      return sections;
    },

    /**
     * Format stitching and output related settings.
     *
     * Combines:
     * - stitching_settings
     * - save_resolution
     *
     * into a single display section.
     */
    formatOutputSettings(scanDetails) {
      const output = {};

      if (scanDetails.stitching_settings) {
        Object.entries(scanDetails.stitching_settings).forEach(([key, value]) => {
          const isObject = value !== null && typeof value === "object" && !Array.isArray(value);

          if (isObject) {
            Object.assign(output, flattenGroup(value, formatKey(key)));
          } else {
            output[`Stitching ${formatKey(key)}`] = formatInfoValue(value);
          }
        });
      }

      if (scanDetails.save_resolution) {
        output["Save Resolution"] = `${formatInfoValue(scanDetails.save_resolution)} px`;
      }

      if (!Object.keys(output).length) return {};

      return {
        output: {
          title: "Output & Stitching",
          items: output,
        },
      };
    },
  },
};
</script>

<style scoped>
.modal-settings {
  max-width: 650px;
  max-height: 100%;
  display: flex;
  flex-direction: column;
}

.settings-grid {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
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
