<!-- This is the main position component for the control tab.

Do not reuse this component until we remove global listeners for move.

This component shows the motor positions in a closed accordion along with the move
and zero position buttons. It also includes the d-pad.
-->
<template>
  <div id="stage-controls">
    <ul uk-accordion="multiple: true">
      <li class="uk-closed">
        <a id="stage-position-accordion" class="uk-accordion-title" href="#"> Position </a>

        <div class="uk-accordion-content">
          <!-- Text boxes to set and view position -->
          <div class="input-and-buttons-container">
            <input
              v-for="(_v, key) in setPosition"
              :id="`stage-position-${key}`"
              :key="`setPosition_${key}`"
              v-model="setPosition[key]"
              class="uk-form-small numeric-setting-line-input"
              type="number"
              @keyup.enter="startMoveTask"
            />

            <icon-button id="stage-position-refresh" icon="sync_alt" @click="updatePosition" />
          </div>

          <action-button
            id="stage-move-absolute"
            ref="moveButton"
            class="uk-margin"
            thing="stage"
            action="move_absolute"
            :submit-data="setPosition"
            :submit-label="'Move'"
            :can-terminate="true"
            :poll-interval="0.05"
            @finished="moveComplete"
            @error="modalError"
          />
          <action-button
            id="stage-set-home"
            class="uk-margin"
            thing="stage"
            action="set_zero_position"
            submit-label="Set Home"
            title="Set current position to (0,0,0)"
            :can-terminate="false"
            @finished="updatePosition"
            @error="modalError"
          />
          <action-button
            id="stage-move-home"
            class="uk-margin"
            thing="stage"
            action="move_to_origin"
            title="Move to (0,0,0)"
            :submit-label="'Move Home'"
            :can-terminate="true"
            :poll-interval="0.05"
            :requires-confirmation="true"
            :confirmation-message="'<b>Remove your sample before continuing</b><br><br>Move the stage to (0, 0, 0)?'"
            @finished="moveComplete"
            @error="modalError"
          />
          <div class="uk-flex uk-flex-center uk-margin">
            <hr class="uk-divider-small" />
          </div>
        </div>
      </li>
    </ul>

    <div class="stage-direction-controls uk-flex uk-flex-column uk-flex-middle uk-margin">
      <stageControlButtons
        id="stage-xy-controls"
        class="uk-margin-remove"
        :show-focus-controls="false"
      />
      <stageControlButtons
        id="stage-z-controls"
        class="uk-margin-remove"
        :show-dpad="false"
      />
    </div>
  </div>
</template>

<script>
import ActionButton from "../../labThingsComponents/actionButton.vue";
import iconButton from "@/components/genericComponents/iconButton.vue";
import stageControlButtons from "./stageControlButtons.vue";
import { eventBus } from "../../../eventBus.js";
import modalMixin from "../../../mixins/modalMixins.js";

export default {
  name: "PaneControl",

  components: {
    ActionButton,
    iconButton,
    stageControlButtons,
  },

  mixins: [modalMixin],

  data: function () {
    return {
      setPosition: null,
      moveLock: false,
      jogging: false,
      // Add timeout tracking
      isUnmounted: false,
      timeoutId: null,
    };
  },

  computed: {
    positionStatusUri: function () {
      return this.thingActionUrl("stage", "position");
    },
  },

  async mounted() {
    // A global signal listener to perform a move action
    eventBus.on("globalMoveEvent", this.move);
    // A global signal listener to update position text boxes
    eventBus.on("globalUpdatePositionEvent", this.updatePosition);
    // A global signal listener to perform a move action in pixels
    eventBus.on("globalMoveInImageCoordinatesEvent", this.onMoveImage);

    // Update the current position in text boxes
    await this.updatePosition();
  },

  beforeUnmount() {
    this.isUnmounted = true;
    if (this.timeoutId) {
      clearTimeout(this.timeoutId);
      this.timeoutId = null;
    }

    // Remove global signal listener to perform a move action
    eventBus.off("globalMoveEvent", this.move);
    eventBus.off("globalUpdatePositionEvent", this.updatePosition);
    eventBus.off("globalMoveInImageCoordinatesEvent", this.onMoveImage);
  },

  methods: {
    timeout(ms) {
      return new Promise((resolve) => {
        if (this.timeoutId) clearTimeout(this.timeoutId);
        this.timeoutId = setTimeout(() => {
          this.timeoutId = null;
          resolve();
        }, ms);
      });
    },

    onMoveImage(payload) {
      this.moveInImageCoordinatesRequest(payload.x, payload.y, payload.absolute);
    },

    async move(payload) {
      const { x, y, z, absolute } = payload;
      // Move the stage, by updating the controls and starting a move task
      // This is equivalent to clicking the "move" button.
      if (this.moveLock) return; // Discard move requests if we're already moving
      if (this.jogging) return; // Discard move requests if a jog is in progress
      // NB moveLock is just  boolean flag - it's not as safe as a "proper" lock.
      this.moveLock = true; // This will also be set by the task submitter, but
      // setting it here avoids multiple moves being requested simultaneously.
      if (absolute) {
        this.setPosition = { x: x, y: y, z: z };
      } else {
        await this.updatePosition();

        // If the component has been unmounted, we should not attempt to update the position
        if (this.isUnmounted) return;

        this.setPosition = {
          x: this.setPosition.x + x,
          y: this.setPosition.y + y,
          z: this.setPosition.z + z,
        };
      }
      await this.$nextTick(); // Wait for Vue to update the position

      // If the component has been unmounted, we should not attempt to start a move task
      if (this.isUnmounted) return;

      await this.startMoveTask();
    },
    async startMoveTask() {
      this.moveLock = true;
      await this.$refs.moveButton.startTask();
    },
    moveComplete() {
      this.updatePosition();
      this.moveLock = false;
    },
    async moveInImageCoordinatesRequest(x, y) {
      // If not movement-locked
      if (!this.moveLock) {
        // Lock move requests
        this.moveLock = true;
        const response = await this.invokeAction(
          "camera_stage_mapping",
          "move_in_image_coordinates",
          {
            x: x,
            y: y,
          },
        );

        // If the component has been unmounted, we should not attempt to poll for completion
        if (this.isUnmounted) return;

        this.pollUntilComplete(
          response.data.href,
          null, // Nothing to do while ongoing
          this.moveComplete, // Call move complete once done.
          200,
        );
      }
    },

    async updatePosition() {
      // Update the position text boxes with the current position of the stage
      const newPos = await this.readThingProperty("stage", "position");

      // Return if network request failed or if the component has been unmounted
      if (!newPos || this.isUnmounted) return;

      this.setPosition = newPos;
    },
  },

  tour: {
    id: "position-control",
    steps: [
      {
        element: "#stage-xy-controls",
        title: "XY stage movement",
        description:
          "Use the directional buttons to move the microscope stage in the XY plane."
      },
      {
        element: "#stage-z-controls",
        title: "Manual focus",
        description: "Use the focus buttons to move the objective up and down.",
      },
    ],
  },
};
</script>
<style scoped>
.stage-direction-controls {
  gap: 22px;
}

.input-and-buttons-container {
  display: flex;
  flex-flow: column wrap;
  place-content: stretch flex-start;
  align-items: center;
  width: 100%;
}

.numeric-setting-line-input {
  flex-grow: 1;
  margin: 5px 0;
  width: 5em;

  /* Stop Firefox showing input spinners, other
  browsers set with block below */
  appearance: textfield;
}

/* Chrome, Safari, Edge, Opera */
.numeric-setting-line-input::-webkit-outer-spin-button,
.numeric-setting-line-input::-webkit-inner-spin-button {
  appearance: none;
}
</style>
