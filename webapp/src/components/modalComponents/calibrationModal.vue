<template>
  <div id="modal-example" ref="calibrationModalEl" uk-modal="bg-close: false;">
    <div v-if="ready" class="uk-modal-dialog uk-modal-body">
      <h2 class="uk-modal-title">Microscope Calibration</h2>
      <div v-show="stepValue == 0">
        <p>
          <b
            >Some important microscope calibration data is currently missing.</b
          >
        </p>
        <p>
          Your microscope will still function, however some functionality will
          be limited, and image quality will likely suffer.
        </p>
        <p>
          <b>Click Next to begin microscope calibration.</b>
        </p>
      </div>

      <div v-show="stepValue == 1">
        <h3>Lens-shading</h3>
        <div v-if="isLSTCalibrated">
          <p>
            <b
              >Your lens-shading table has already been calibrated. Click Next
              to move on.</b
            >
          </p>
        </div>
        <div v-else>
          <p>
            <b
              >Follow the important steps below before starting lens-shading
              calibration!</b
            >
          </p>
          <ul class="uk-list uk-list-bullet">
            <li>Remove any samples from your microscope</li>
            <li>Ensure your illumination is on and properly fixed in place</li>
          </ul>

          <miniStreamDisplay
            v-if="stepValue == 1"
            class="mini-preview"
          ></miniStreamDisplay>

          <p>Once you're ready, click auto-calibrate.</p>

          <cameraCalibrationSettings
            :show-extra-settings="false"
            :camera-uri="cameraUri"
          ></cameraCalibrationSettings>
        </div>
      </div>

      <div v-show="stepValue == 2">
        <h3>Insert a sample</h3>
        <p>
          Place a slide on your stage, with the sample facing the objective.
        </p>
        <p>
          The ideal sample is full of features, so it's obvious when the stage has moved.
          Don't worry about focus for now, that's the next step.
        </p>
        
        </div>

        <miniStreamDisplay
          v-if="stepValue == 2"
          class="mini-preview"
        ></miniStreamDisplay>

      <div v-show="stepValue == 3">
        <h3>Adjust z height</h3>
        <p>
          Adjust the z position of 
          the stage using the buttons below, until the 
          sample is in focus.
        </p>
        <p>
          You may also adjust the z position with <b>page up</b> and <b>page down</b>.
        </p>

        <miniStreamDisplay
          v-if="stepValue == 3"
          class="mini-preview"
        ></miniStreamDisplay>
        <div class="action-button-container">
          <action-button
          class="moveZ"
          thing="stage"
          action="move_relative"
          :button-primary="false"
          :submit-data="{ x: 0, y: 0, z: -100}"
          :submit-label="' - '"
          :hideOnRun="false"
          :can-terminate="false"
          />
          <action-button
          class="moveZ"
          thing="stage"
          action="move_relative"
          :button-primary="false"
          :submit-data="{ x: 0, y: 0, z: 100}"
          :submit-label="'+'"
          :can-terminate="false"
          :hideOnRun="false"
          />
        </div>
      </div>

      <div v-show="stepValue == 4">
        <h3>Camera-stage mapping</h3>
        <div v-if="isCSMCalibrated">
          <p>
            <b
              >Your camera-stage mapping has already been calibrated. Click Next
              to move on.</b
            >
          </p>
        </div>
        <div v-else-if="!canCSMCalibrated">
          <p>
            <b
              >No stage connected. Please skip this step, or connect a valid
              stage, then reboot your microscope.</b
            >
          </p>
        </div>
        <div v-else>
          <p>
            Your sample should be in focus, with obvious features. <br>
            Your stage should be reasonably centred, with room to move on all sides.
          </p>

          <miniStreamDisplay
            v-if="stepValue == 4"
            class="mini-preview"
          ></miniStreamDisplay>

          <p>Click Auto-Calibrate Using Camera to begin stage calibration.</p>

          <CSMCalibrationSettings
            :show-extra-settings="false"
          ></CSMCalibrationSettings>
        </div>
      </div>

      <div v-show="stepValue == 5">
        <p>
          <b>Calibration complete</b>
        </p>
        <p>
          Click Finish to return to your microscope, or Restart to re-run the
          calibration routine
        </p>
      </div>

      <p class="uk-text-right">
        <button
          v-show="stepValue == 0"
          class="uk-button uk-button-default uk-modal-close"
          type="button"
        >
          Cancel
        </button>
        <button
          v-show="stepValue == 5"
          class="uk-button uk-button-default"
          type="button"
          @click="restart()"
        >
          Restart
        </button>
        <button
          v-show="stepValue < 5"
          class="uk-button uk-button-primary uk-margin-left"
          type="button"
          @click="increment()"
        >
          Next
        </button>
        <button
          v-show="stepValue == 5"
          class="uk-button uk-button-primary uk-margin-left"
          type="button"
          @click="hide()"
        >
          Finish
        </button>
      </p>
    </div>
  </div>
</template>

<script>
import cameraCalibrationSettings from "../tabContentComponents/settingsComponents/cameraSettingsComponents/cameraCalibrationSettings.vue";
import CSMCalibrationSettings from "../tabContentComponents/settingsComponents/CSMSettingsComponents/CSMCalibrationSettings.vue";
import miniStreamDisplay from "../genericComponents/miniStreamDisplay.vue";
import ActionButton from "../labThingsComponents/actionButton.vue";

export default {
  name: "CalibrationModal",

  components: {
    cameraCalibrationSettings,
    CSMCalibrationSettings,
    miniStreamDisplay,
    ActionButton
  },

  data: function() {
    return {
      ready: false,
      stepValue: 0,
      isCSMCalibrated: undefined,
      isLSTCalibrated: undefined
    };
  },

  computed: {
    canCSMCalibrated: function() {
      // Assert CSM extension is enabled
      return this.thingAvailable("camera_stage_mapping");
    },
    canLSTCalibrated: function() {
      // Assert LST extension is enabled
      return (
        "calibrate_lens_shading" in this.thingDescription("camera").actions
      );
    },
    isUseful: function() {
      var CSMUseful = this.canCSMCalibrated && !this.isCSMCalibrated;
      var LSTUseful = this.canLSTCalibrated && !this.isLSTCalibrated;
      return CSMUseful || LSTUseful;
    },
    cameraUri: function() {
      return `${this.$store.getters.baseUri}/camera/`;
    }
  },

  mounted() {
    this.$refs["calibrationModalEl"].addEventListener("hidden", this.onHide);
  },

  methods: {
    show: async function() {
      // Check if the camera and stage are calibrated, if they can be
      if (this.canCSMCalibrated) {
        let csm = await this.readThingProperty(
          "camera_stage_mapping",
          "image_to_stage_displacement_matrix",
          true
        );
        this.isCSMCalibrated = Boolean(csm);
      }
      if (this.canLSTCalibrated) {
        this.isLSTCalibrated = await this.readThingProperty(
          "camera",
          "lens_shading_is_static"
        );
      }
      // Check if this calibration wizard can actually do anything useful
      if (this.isUseful) {
        this.ready = true;
        this.stepValue = 0;
        // Show the modal
        var el = this.$refs["calibrationModalEl"];
        this.showModalElement(el); // Calls the mixin
      } else {
        // If not useful, we just return the onClose event immediately
        this.onHide();
      }
    },

    // Forces modal to show on button press
    force_show: function() {
      this.ready = true;
      this.stepValue = 1;
      this.force = true
        // Show the modal
        var el = this.$refs["calibrationModalEl"];
        this.showModalElement(el); // Calls the mixin
    },

    restart: function() {
      if (this.force == true){
        this.stepValue = 1
      } else {
        this.stepValue = 0
      }
    },

    hide: function() {
      // Show the modal
      var el = this.$refs["calibrationModalEl"];
      this.hideModalElement(el); // Calls the mixin
      this.ready = false;
    },

    onHide: function() {
      this.$emit("onClose");
    },

    decrement: function() {
      if (this.stepValue > 0) {
        this.stepValue = this.stepValue - 1;
      }
    },

    increment: function() {
      // Upper bound on section number
      if (this.stepValue < 5) {
        this.stepValue = this.stepValue + 1;
        return true;
      }
    }
  }
};
</script>

<style scoped>
.mini-preview {
  width: 75%;
  margin-left: auto;
  margin-right: auto;
}
.action-button-container {
  display: flex;
  flex-direction: row;   /* Stack vertically */
  justify-content: center;  /* Left align */
  gap: 8px;                  /* Small space between buttons */
  margin-top: 4px;           /* Gap from image */
}
>>> .moveZ .uk-button.uk-width-1-1 {
  line-height: 50px;
  font-size: 50px !important;
  height: 60px; 
  padding-bottom: 46px;
  margin: 0;                 /* Remove default margin */
  width: 120px;
  min-width: 80px;
}
</style>
