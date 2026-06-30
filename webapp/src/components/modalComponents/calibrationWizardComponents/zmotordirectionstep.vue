<template>
  <div>
    <p>First, let's check your stage's z motor direction.</p>
    <p>
      Looking at the exposed z gear from above, which way does it turn when you press and hold the
      button below?
    </p>
    <div class="uk-margin uk-flex uk-flex-center">
      <button
        class="uk-button uk-button-primary jog-z-btn"
        type="button"
        @pointerdown="jogZ"
        @pointerup="jogZStop"
        @pointercancel="jogZStop"
      >
        <span class="material-symbols-outlined sync-icon"> add </span>
      </button>
    </div>
    <div class="uk-margin uk-flex">
      <button
        class="uk-button uk-button-default uk-width-1-2 uk-button-primary"
        type="button"
        @click="selectRightToLeft"
      >
        Right to left (anti-clockwise)
      </button>
      <action-button
        class="uk-width-1-2"
        thing="stage"
        action="invert_axis_direction"
        :submit-data="{ axis: 'z' }"
        submit-label="Left to right (clockwise)"
        @response="selectLeftToRight"
      />
    </div>
  </div>
</template>

<script>
import ActionButton from "../../labThingsComponents/actionButton.vue";

export default {
  name: "ZMotorDirectionStep",

  components: {
    ActionButton,
  },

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
    selectRightToLeft() {
      this.$emit("advance");
    },
    selectLeftToRight() {
      this.$emit("advance");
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
</style>
