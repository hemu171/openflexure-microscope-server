<template>
  <div id="scan-settings-modal" ref="modalEl" uk-modal>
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

<script>
import UIkit from "uikit";

export default {
  name: "ScanSettingsModal",

  props: {
    scanDetails: {
      type: Object,
      default: null,
    },
  },

  computed: {
    /*
     Groups and formats settings dictionaries and strings
     */
    formattedSettings() {
      if (!this.scanDetails) return null;

      // sections are the different headers, depending on where the data comes from
      const sections = {};

      // Parse `settings` (General + nested param objects)
      if (this.scanDetails.settings) {
        const general = {};
        const nested = {};

        // loop through all keys and values, extracting the formatted keys and values
        Object.entries(this.scanDetails.settings).forEach(([k, v]) => {
          if (v !== null && typeof v === "object" && !Array.isArray(v)) {
            nested[k] = v;
          } else {
            general[this.formatKey(k)] = this.parseValue(v);
          }
        });

        if (Object.keys(general).length) {
          sections.__general = { title: "General Settings", items: general };
        }

        Object.entries(nested).forEach(([subKey, subObj]) => {
          sections[subKey] = {
            title: this.formatKey(subKey),
            items: this.flattenGroup(subObj),
          };
        });
      }

      // Parse `stitching_settings` & `save_resolution`
      const output = {};
      if (this.scanDetails.stitching_settings) {
        Object.entries(this.scanDetails.stitching_settings).forEach(([k, v]) => {
          if (v !== null && typeof v === "object" && !Array.isArray(v)) {
            Object.assign(output, this.flattenGroup(v, `${this.formatKey(k)} `));
          } else {
            output[`Stitching ${this.formatKey(k)}`] = this.parseValue(v);
          }
        });
      }
      if (this.scanDetails.save_resolution) {
        output["Save Resolution"] = this.parseValue(this.scanDetails.save_resolution) + " px";
      }

      if (Object.keys(output).length) {
        sections.__output = { title: "Output & Stitching", items: output };
      }

      return Object.keys(sections).length ? sections : null;
    },
  },

  methods: {
    /*
    Format value as a tuple, bool, null, or just return the value.
    */
    parseValue(val) {
      if (Array.isArray(val)) return val.join(" x ");
      if (typeof val === "boolean") return val ? "Yes" : "No";
      if (val === null || val === undefined) return "—";
      return val;
    },
    /*
    Format key from snake_case to text with capital letters and spaces
    */
    formatKey(key) {
      return key
        .split("_")
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join(" ");
    },
    /*
    Flatten a (possibly nested) settings object into a single flat
    { label: value } map, so any depth of nested param objects still
    renders as plain key/value rows rather than "[object Object]".
    Labels from nested levels are prefixed for context.
    */
    flattenGroup(obj, prefix = "") {
      const items = {};
      Object.entries(obj).forEach(([k, v]) => {
        const label = `${prefix}${this.formatKey(k)}`;
        if (v !== null && typeof v === "object" && !Array.isArray(v)) {
          Object.assign(items, this.flattenGroup(v, `${label} `));
        } else {
          items[label] = this.parseValue(v);
        }
      });
      return items;
    },
    open() {
      UIkit.modal(this.$refs.modalEl).show();
    },
    close() {
      UIkit.modal(this.$refs.modalEl).hide();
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
