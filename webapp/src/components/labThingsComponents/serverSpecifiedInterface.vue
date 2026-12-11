<template>
  <div
    v-for="(element, index) in elements"
    :key="index"
    :class="
      element.element_type === 'stream_display' ? 'server-specified-stream-slot' : 'uk-margin'
    "
  >
    <!-- eslint-disable vue/no-v-html -->
    <component :is="'h' + element.level" v-if="element.element_type === 'header_block'">
      <span v-html="element.text"></span>
    </component>
    <p v-if="element.element_type === 'text_block'" v-html="element.text"></p>
    <ul v-if="element.element_type === 'bullet_block'">
      <li
        v-for="(bulletText, bulletIndex) in element.bullets"
        :key="'bullet-' + bulletIndex"
        v-html="bulletText"
      ></li>
    </ul>
    <!-- eslint-enable -->
    <server-specified-property-control
      v-else-if="element.element_type === 'property_control'"
      :property-data="element"
      @changed="propertyChanged(index, $event)"
    />
    <server-specified-action-button
      v-else-if="element.element_type === 'action_button'"
      :action-data="element"
      @request-update="$emit('requestUpdate')"
    />
    <server-specified-action-button-with-log
      v-else-if="element.element_type === 'action_button_with_log'"
      :action-data="element"
      @request-update="$emit('requestUpdate')"
    />
    <simple-accordion
      v-else-if="element.element_type === 'accordion'"
      :title="element.title"
      :highlighted="changedProperties[index]"
    >
      <server-specified-interface
        :elements="element.children"
        @request-update="$emit('requestUpdate')"
        @changed="propertyChanged(index, $event)"
      />
    </simple-accordion>
    <server-specified-stream-display
      v-else-if="element.element_type === 'stream_display'"
      :stream-display-data="element"
    />
    <div v-else-if="element.element_type === 'container'" :class="element.css_class">
      <server-specified-interface
        :elements="element.children"
        @request-update="$emit('requestUpdate')"
        @changed="propertyChanged(index, $event)"
      />
    </div>
  </div>
</template>

<script>
import SimpleAccordion from "../genericComponents/simpleAccordion.vue";
import ServerSpecifiedPropertyControl from "./serverSpecifiedPropertyControl.vue";
import ServerSpecifiedActionButton from "./serverSpecifiedActionButton.vue";
import ServerSpecifiedActionButtonWithLog from "./serverSpecifiedActionButtonWithLog.vue";
import ServerSpecifiedStreamDisplay from "./serverSpecifiedStreamDisplay.vue";

export default {
  name: "ServerSpecifiedInterface",

  components: {
    SimpleAccordion,
    ServerSpecifiedPropertyControl,
    ServerSpecifiedActionButton,
    ServerSpecifiedActionButtonWithLog,
    ServerSpecifiedStreamDisplay,
  },

  props: {
    elements: {
      type: Array,
      required: true,
    },
  },

  emits: ["requestUpdate", "changed"],

  data() {
    return {
      changedProperties: {},
    };
  },

  computed: {
    settingsChanged() {
      return Object.values(this.changedProperties).some(Boolean);
    },
  },

  watch: {
    settingsChanged: {
      immediate: true,
      handler(val) {
        this.$emit("changed", val);
      },
    },
  },

  methods: {
    propertyChanged(index, changed) {
      this.changedProperties[index] = changed;
    },
  },
};
</script>

<style lang="less">
.server-specified-stream-slot {
  flex: 1 1 0;
  min-height: 0;
}
</style>
