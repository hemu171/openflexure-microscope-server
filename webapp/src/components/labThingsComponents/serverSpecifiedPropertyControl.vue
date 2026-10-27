<template>
  <property-control
    :id="`property-control-${propertyData.thing}-${propertyData.property_name}`"
    :thing="propertyData.thing"
    :property-name="propertyData.property_name"
    :thing-name="propertyData.thing"
    :label="propertyData.label"
    :read-back="propertyData.read_back"
    :read-back-delay="propertyData.read_back_delay"
    :options="propertyData.options"
    :step="propertyData.step"
    :is-broken="propertyData.broken"
    :input-style="propertyData.input_style"
    @changed="$emit('changed', $event)"
  />
</template>

<script>
import PropertyControl from "./propertyControl.vue";

// Export main app
export default {
  name: "ServerSpecifiedPropertyControl",

  components: {
    PropertyControl,
  },

  props: {
    propertyData: {
      type: Object,
      required: true,
    },
  },

  emits: ["changed"],
};
</script>

<style lang="less"></style>
