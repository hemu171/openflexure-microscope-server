<template>
  <div id="captureControl">
    <p class="menu-subheading">Image Capture</p>

    <label for="saveLocation">On capture:</label>

    <select id="saveLocation" v-model="saveLocation" class="uk-select uk-width-1-1">
      <option value="gallery">Save to gallery</option>
      <option value="download">Download</option>
    </select>

    <div class="uk-margin">
      <label>
        <input v-model="zStackEnabled" class="uk-checkbox" type="checkbox" />
        Enable Z Stack
      </label>
    </div>

    <!-- Z-stack settings are provided by the server -->
    <server-specified-interface v-if="zStackEnabled" :elements="zStackSettings" />

    <div class="uk-margin">
      <!-- Normal capture statically defined in Vue -->
      <action-button
        v-if="!zStackEnabled"
        thing="camera"
        action="capture"
        :submit-data="submitData"
        submit-label="Capture"
        :submit-on-event="'globalCaptureEvent'"
        @response="handleCaptureResponse"
        @error="modalError"
      />

      <!-- Z-stack capture action statically defined -->
      <action-button
        v-else
        thing="autofocus"
        action="capture_z_stack"
        submit-label="Capture Z Stack"
        :button-primary="true"
        :can-terminate="true"
        @error="modalError"
      />
    </div>
  </div>
</template>

<script>
import axios from "axios";
import ActionButton from "@/components/labThingsComponents/actionButton.vue";
import ServerSpecifiedInterface from "@/components/labThingsComponents/serverSpecifiedInterface.vue";

export default {
  name: "CaptureControl",

  components: {
    ActionButton,
    ServerSpecifiedInterface,
  },

  data: function () {
    return {
      saveLocation: "gallery",
      zStackEnabled: false,
      zStackSettings: [],
    };
  },

  computed: {
    submitData() {
      return {
        capture_mode: "standard",
        retain_image: this.saveLocation === "gallery",
      };
    },
  },

  async created() {
    this.zStackSettings = (await this.getThingEndpoint("autofocus", "z_stack_settings_ui")) || [];
  },

  methods: {
    handleCaptureResponse: async function (response) {
      // Retrieve the captured image and save it
      if (this.saveLocation === "gallery") return;
      let imageUri = response.output.href;
      if (!imageUri) {
        this.modalError("No image URI returned from capture task.");
        return;
      }
      // To save the returned data, we make a virtual link and click it
      let imageResponse = await axios.get(imageUri, { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([imageResponse.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `OFM_${new Date().toISOString()}.jpeg`);
      document.body.appendChild(link);
      link.click();
    },
  },
};
</script>
