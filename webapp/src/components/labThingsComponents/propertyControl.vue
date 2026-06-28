<template>
  <div v-if="!isBroken">
    <template v-if="showSlider">
      <label>
        <b>{{ label }}:</b> {{ modelValue }}
      </label>
      <input
        v-model.number="modelValue"
        type="range"
        :min="propertyDescription?.minimum ?? 0"
        :max="propertyDescription?.maximum ?? 33333"
        :step="step ?? propertyDescription?.multipleOf ?? 1"
        class="uk-range"
        @change="writeProperty(modelValue)"
      />
      <div class="slider-labels">
        <span>{{ propertyDescription?.minimum ?? 0 }}</span>
        <span>{{ propertyDescription?.maximum ?? 33333 }}</span>
      </div>
    </template>
    <input-from-schema
      v-else
      v-model="modelValue"
      :data-schema="propertyDescription"
      :label="label"
      :animate="animate"
      :options="options"
      :step="step"
      @request-update="readProperty"
      @send-value="writeProperty"
      @animation-shown="resetAnimate"
    />
  </div>
  <div
    v-else
    class="ui-element-broken"
    :title="`${thingName} has no property &quot;${propertyName}&quot;.`"
  >
    <span class="material-symbols-outlined ui-element-error-icon"> error </span> {{ label }}
  </div>
</template>

<script>
import { formatValue } from "@/js_utils/formatter.mjs";
import InputFromSchema from "./inputFromSchema.vue";

export default {
  name: "PropertyControl",

  components: {
    InputFromSchema,
  },

  props: {
    label: {
      type: String,
      default: "",
    },
    propertyName: {
      type: String,
      required: true,
    },
    thingName: {
      type: String,
      required: true,
    },
    readBack: {
      type: Boolean,
      required: false,
      default: false,
    },
    readBackDelay: {
      type: Number,
      default: 1000,
      required: false,
    },
    options: {
      type: Object,
      default: null,
      required: false,
    },
    step: {
      type: Number,
      default: null,
      required: false,
    },
    isBroken: {
      type: Boolean,
      required: false,
      default: false,
    },
    showSlider: {
      type: Boolean,
      required: false,
      default: false,
    },
  },

  data() {
    return {
      modelValue: undefined,
      animate: false,
    };
  },

  computed: {
    propertyDescription: function () {
      const td = this.wotStore.thingDescriptions[this.thingName];
      // Return `undefined` if the thing doesn't exist or has no properties
      if (!td || !td.properties) return undefined;
      // JS returns `undefined` if this property name doesn't exist
      return td.properties[this.propertyName];
    },
  },

  watch: {
    propertyDescription: function () {
      // Ensure we read the property once the URL is known
      this.readProperty();
    },
  },

  mounted: function () {
    // Read the property when we're mounted - usually this won't
    // work because the URL isn't set yet. However, it's helpful if
    // the app is reloaded (e.g. from a dev server).
    if (this.modelValue == undefined) {
      this.readProperty();
    }
  },

  methods: {
    readProperty: async function () {
      if (this.isBroken) return;
      let data = await this.readThingProperty(this.thingName, this.propertyName);
      this.modelValue = data;
      return data;
    },
    writeProperty: async function (requestedValue) {
      try {
        this.modelValue = requestedValue;
        await this.writeThingProperty(this.thingName, this.propertyName, requestedValue);
        if (this.readBack) {
          await new Promise((r) => setTimeout(r, this.readBackDelay));
          let newVal = await this.readProperty();
          if (newVal == requestedValue) {
            this.animate = true;
          } else {
            this.animate = true;
            await this.modalNotify(
              `Set ${this.label} to ${formatValue(
                newVal,
              )} (closest valid value to requested ${formatValue(requestedValue)}).`,
            );
          }
        } else {
          this.animate = true;
        }
      } catch (error) {
        // Use mixin to display error
        this.modalError(error);
        // Re-read property to try to update to server value
        this.readProperty();
      }
    },
    resetAnimate: function () {
      this.animate = false;
    },
  },
};
</script>

<style scoped>
.slider-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.85em;
  color: #666;
  margin-top: 2px;
}
</style>