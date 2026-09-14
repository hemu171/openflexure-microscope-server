<template>
  <div v-if="validatedInputStyle === 'Default'" class="uk-inline number-wrapper">
    <input
      ref="numericalInput"
      :value="modelValue"
      class="uk-form-small property-input numeric-property"
      :class="inputClass"
      :disabled="disabled"
      type="number"
      :min="min"
      :max="max"
      :step="step"
      @input="onNumericalInput"
      @focusout="$emit('focusout', $event)"
      @keydown="$emit('keydown', $event)"
      @animationend="$emit('animationend', $event)"
    />
    <div class="spinner-buttons">
      <button type="button" tabindex="-1" @click="$emit('increment', 1)" @mousedown="spinnerClick">
        ▲
      </button>
      <button type="button" tabindex="-1" @click="$emit('increment', -1)" @mousedown="spinnerClick">
        ▼
      </button>
    </div>
  </div>
  <div v-if="validatedInputStyle === 'DurationHMS'" class="uk-inline number-wrapper">
    <div ref="durationContainer" class="duration-hms" @focusout="onDurationFocusOut">
      <input
        ref="hoursInput"
        v-model.number="hours"
        type="number"
        :class="inputClass"
        min="0"
        class="property-input numeric-property hour-input"
        @beforeinput="validateDurationInput"
        @input="onDurationInput"
        @keydown="$emit('keydown', $event)"
        @animationend="$emit('animationend', $event)"
      />
      <span>h</span>

      <input
        ref="minutesInput"
        v-model.number="minutes"
        type="number"
        :class="inputClass"
        min="0"
        max="59"
        class="property-input numeric-property min-sec-input"
        @beforeinput="validateDurationInput"
        @input="onDurationInput"
        @keydown="$emit('keydown', $event)"
      />
      <span>m</span>

      <input
        ref="secondsInput"
        v-model.number="seconds"
        type="number"
        :class="inputClass"
        min="0"
        max="59"
        class="property-input numeric-property min-sec-input"
        @beforeinput="validateDurationInput"
        @input="onDurationInput"
        @keydown="$emit('keydown', $event)"
      />
      <span>s</span>
    </div>
  </div>
</template>

<script>
export default {
  name: "NumericalInput",

  props: {
    inputClass: {
      type: Object,
      default: () => ({}),
    },
    modelValue: {
      type: [Number, String],
      default: undefined,
    },
    disabled: {
      type: Boolean,
      default: undefined,
    },
    min: {
      type: Number,
      default: undefined,
    },
    max: {
      type: Number,
      default: undefined,
    },
    step: {
      type: [Number, String],
      default: "Any",
    },
    inputStyle: {
      type: String,
      default: "Default",
    },
  },
  emits: ["update:modelValue", "input", "increment", "focusout", "keydown", "animationend"],

  data() {
    return {
      hours: undefined,
      minutes: undefined,
      seconds: undefined,
    };
  },

  computed: {
    validatedInputStyle() {
      const validStyles = ["Default", "DurationHMS"];
      if (validStyles.includes(this.inputStyle)) return this.inputStyle;
      console.error(`Numerical input style ${this.inputStyle} is not recognised.`);
      return "Default";
    },
  },

  watch: {
    modelValue: {
      deep: true,
      handler() {
        if (this.validatedInputStyle !== "DurationHMS") return;
        this.hours = Math.floor(this.modelValue / 3600);
        this.minutes = Math.floor((this.modelValue % 3600) / 60);
        this.seconds = this.modelValue % 60;
      },
    },
  },

  methods: {
    onNumericalInput(event) {
      const value = event.target.valueAsNumber;
      // Update v-model, try to update as a number, but fall back to the string if
      // the input is non-numeric.
      this.$emit("update:modelValue", Number.isNaN(value) ? event.target.value : value);

      // Also notify parent that input happened
      this.$emit("input", event);
    },
    /**
     * Grab focus for the numerical input when a spinner is clicked.
     */
    spinnerClick(event) {
      event.preventDefault();
      this.$refs.numericalInput.focus();
    },
    /**
     * Validate that any character typed is a number and reject it otherwise.
     *
     * This is run on the beforeinput event, allowing us to block characters we don't
     * want typed. This is used as typing letters can cause the component to get
     * confused.
     */
    validateDurationInput(event) {
      if (event.data !== null && !/^\d+$/.test(event.data)) {
        event.preventDefault();
      }
    },
    onDurationInput(event) {
      this.$emit("update:modelValue", this.hours * 3600 + this.minutes * 60 + this.seconds);

      // Also notify parent that input happened
      this.$emit("input", event);
    },
    /**
     * Ensure that the focusout event is emitted consistently.
     *
     * `focusout` is an event used to send the property value to the server once the user
     * navigates away. This catches the focusout event from all children of the combined
     * duration control, but only raises it if the new focus is not within that control.
     * This prevents sending the value to the server when the user navigates from the
     * minutes to the seconds input.
     */
    onDurationFocusOut(event) {
      const newFocus = event.relatedTarget;
      if (newFocus && this.$refs.durationContainer.contains(newFocus)) {
        return;
      }

      this.durationHasFocus = false;
      this.$emit("focusout", event);
    },
  },
};
</script>

<style scoped>
/* Hide standard spinners as it isn't possible to customise the browser ones. */
.numeric-property {
  appearance: textfield;
}

.numeric-property::-webkit-outer-spin-button,
.numeric-property::-webkit-inner-spin-button {
  appearance: none;
}

.number-wrapper {
  display: flex;
  flex-flow: row wrap;
  place-content: stretch flex-start;
  align-items: center;
  flex-grow: 1;
}

.spinner-buttons {
  position: absolute;
  right: 4px;
  top: 1px;
  bottom: 5px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.spinner-buttons button {
  height: 45%;
  padding: 0 6px;
  line-height: 1;
  font-size: 10px;
  border: none;
  background: transparent;
  cursor: pointer;
  color: #888;
}

.hour-input {
  max-width: 3em;
  text-align: right;
}

.min-sec-input {
  max-width: 2em;
  text-align: right;
}
</style>
