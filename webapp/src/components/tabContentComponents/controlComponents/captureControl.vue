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
        <input
          v-model="zStackEnabled"
          class="uk-checkbox"
          type="checkbox"
        />
        Enable Z Stack
      </label>
    </div>

    <fieldset :disabled="!zStackEnabled">
      <div class="uk-margin">
        <label for="zStackDz">Z step (steps):</label>
        <input
          id="zStackDz"
          v-model.number="zStackDz"
          class="uk-input"
          type="number"
          min="1"
        />
      </div>

      <div class="uk-margin">
        <label for="zStackImages">Number of images:</label>
        <input
          id="zStackImages"
          v-model.number="zStackImages"
          class="uk-input"
          type="number"
          min="1"
        />
      </div>

      <div class="uk-margin">
        <label for="zStackOrigin">Stack position:</label>
        <select
          id="zStackOrigin"
          v-model="zStackOrigin"
          class="uk-select uk-width-1-1"
        >
          <option value="start">Start at current position</option>
          <option value="centre">Centre on current position</option>
        </select>
      </div>

      <div class="uk-margin">
        <label>
          <input
            v-model="zStackAutofocus"
            class="uk-checkbox"
            type="checkbox"
          />
          Autofocus first
        </label>
      </div>
    </fieldset>

    <div class="uk-margin">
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

      <action-button
        v-else
        thing="autofocus"
        action="capture_z_stack"
        :submit-data="zStackSubmitData"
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

export default {
  name: "CaptureControl",

  components: {
    ActionButton,
  },

  data: function () {
    return {
      saveLocation: "gallery",

      zStackEnabled: false,
      zStackDz: 100,
      zStackImages: 5,
      zStackAutofocus: false,
      zStackOrigin: "centre",
    };
  },

  computed: {
    submitData() {
      return {
        capture_mode: "standard",
        retain_image: this.saveLocation === "gallery",
      };
    },

    zStackSubmitData() {
      return {
        dz: this.zStackDz,
        images: this.zStackImages,
        autofocus: this.zStackAutofocus,
        origin: this.zStackOrigin,
      };
    },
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
