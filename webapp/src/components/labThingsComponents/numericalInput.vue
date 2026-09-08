<template>
  <div class="uk-inline number-wrapper">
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
  },
  emits: ["update:modelValue", "input", "increment"],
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
</style>
