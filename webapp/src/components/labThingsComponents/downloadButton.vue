<template>
  <action-button
    v-if="buttonType === 'Action'"
    :thing="apiCall.thing"
    :action="apiCall.action"
    :submit-data="apiCall.submit_data"
    :submit-label="buttonLabel"
    :can-terminate="false"
    :button-primary="buttonPrimary"
    @click="$emit('click')"
    @response="downloadFile"
    @error="modalError"
  />
  <endpoint-button
    v-else-if="buttonType === 'Endpoint'"
    :button-primary="buttonPrimary"
    :button-label="buttonLabel"
    :is-disabled="isDisabled"
    :url="url"
    :download="filename"
    @click="$emit('click')"
  />
  <endpoint-button
    v-else
    button-label="Error: Unknown API"
    :is-disabled="true"
    url=""
    @click="$emit('click')"
  />
</template>

<script>
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";
import ActionButton from "./actionButton.vue";
import EndpointButton from "./endpointButton.vue";

export default {
  name: "DownloadButton",

  components: {
    ActionButton,
    EndpointButton,
  },

  props: {
    buttonPrimary: {
      type: Boolean,
      required: false,
      default: true,
    },
    /**
     * An object that includes data on how to download.
     *
     * Either:
     * - thing/action/submit data for an action.
     * - a url for an endpoint specified relative to the data mountpoint.
     */
    apiCall: {
      type: Object,
      required: true,
    },
    isDisabled: {
      type: Boolean,
      required: false,
      default: false,
    },
    buttonLabel: {
      type: String,
      required: false,
      default: "Download",
    },
    filename: {
      type: String,
      required: false,
      default: "",
    },
  },

  emits: ["click"],

  computed: {
    ...mapState(useSettingsStore, ["baseUri"]),
    buttonType() {
      if ("url" in this.apiCall) return "Endpoint";
      if ("thing" in this.apiCall) return "Action";
      console.error("Download button has unknown API");
      return null;
    },
    url() {
      if (this.buttonType !== "Endpoint") return null;
      return `${this.baseUri}/data/${this.apiCall.url}`;
    },
  },
  methods: {
    async downloadFile(response) {
      const url = response.output.href;
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", this.filename);
      document.body.appendChild(link);
      link.click();
    },
  },
};
</script>

<style lang="less" scoped>
@import url("../../assets/less/variables.less");

a.uk-button-disabled {
  pointer-events: none;
}
</style>
