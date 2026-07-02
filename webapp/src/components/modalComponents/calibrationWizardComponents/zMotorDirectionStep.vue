<template>
  <div>
    <p>
      Looking at the exposed z gear from above, which way does it turn when you press and hold the
      <b>Turn z motor</b> button below?
    </p>
    <div class="uk-margin uk-flex uk-flex-center">
      <button
        class="uk-button uk-button-primary jog-z-btn"
        type="button"
        @pointerdown="jogZ"
        @pointerup="jogZStop"
        @pointercancel="jogZStop"
      >
        <span>Turn z motor</span>
      </button>
    </div>

    <!-- Direction selection -->
    <div class="uk-margin uk-flex">
      <!-- Anti-clockwise column -->
      <div class="uk-width-1-2 dir-option">
        <img
          src="/direction_AC.png"
          alt="Anti-clockwise"
          class="dir-image clickable"
          @click="selectDir"
        />

        <button
          class="uk-button uk-button-default uk-width-1-1 uk-button-primary"
          type="button"
          @click="selectDir"
        >
          Anti-clockwise
        </button>
      </div>

      <!-- Clockwise column -->
      <div class="uk-width-1-2 dir-option">
        <img
          src="/direction_CW.png"
          alt="Clockwise"
          class="dir-image clickable"
          @click="triggerClockwise"
        />

        <button
          class="uk-button uk-button-default uk-width-1-1 uk-button-primary"
          type="button"
          @click="triggerClockwise"
        >
          Clockwise
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import ActionButton from "../../labThingsComponents/actionButton.vue";

export default {
  name: "ZMotorDirectionStep",

  emits: ["advance", "awaiting-user"],

  data: function () {
    return {
      jogIntervalId: null,
      jogDistance: 100,
      jogTime: 300,
    };
  },

  mounted() {
    this.$emit("awaiting-user", true);
  },

  methods: {
    jogZ(pointerEvent) {
      if (pointerEvent.button !== 0) return;

      if (this.jogIntervalId) {
        clearInterval(this.jogIntervalId);
      }

      pointerEvent.target.setPointerCapture(pointerEvent.pointerId);

      let invokeJog = () => this.invokeAction("stage", "jog", { z: this.jogDistance });
      invokeJog();
      this.jogIntervalId = setInterval(invokeJog, this.jogTime);
    },
    jogZStop() {
      if (this.jogIntervalId) {
        clearInterval(this.jogIntervalId);
      }
      this.invokeAction("stage", "jog", { stop: true });
    },
    // Once a direction is selected, advance
    selectDir() {
      this.$emit("advance");
    },
    // If motor moves clockwise, invert z direction, then progress to next step
    triggerClockwise() {
      this.invokeAction("stage", "invert_axis_direction", { axis: "z" }).then(() => {
        this.selectDir();
      });
    },
  },
};
</script>

<style lang="less">
.jog-z-btn {
  display: flex;
  align-items: center;
  padding: 0 30px;
  gap: 4px;
}

.dir-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  margin: 5px;
}

.dir-image {
  width: 70%;
  height: auto;
}

.clickable {
  cursor: pointer;
}

.dir-option button {
  text-align: center;
}
</style>
