<template>
  <div :id="`server-specified-tab-${thing}`" uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div :id="`server-specified-tab-${thing}-controls`" class="control-component">
      <server-specified-interface :id="`server-specified-interface-${thing}`" :elements="elements" />
    </div>
    <div class="view-component uk-width-expand">
      <streamDisplay :stream-id="setStreamId" />
    </div>
  </div>
</template>

<script>
import ServerSpecifiedInterface from "./serverSpecifiedInterface.vue";
import streamDisplay from "@/components/tabContentComponents/streamContent.vue";

export default {
  name: "ServerSpecifiedTab",

  components: {
    ServerSpecifiedInterface,
    streamDisplay,
  },

  props: {
    thing: {
      type: String,
      required: true,
    },
  },

  data() {
    return {
      setStreamId: this.$options.name,
      elements: [],
      loading: true,
    };
  },

  watch: {
    thing: {
      immediate: true,

      async handler(newThing) {
        this.loading = true;
        this.error = null;

        try {
          this.elements = await this.getThingEndpoint(newThing, "tab_ui");
        } catch (error) {
          this.error = error;
          this.elements = [];
        } finally {
          this.loading = false;
        }
      },
    },
  },
};
</script>

<style lang="less"></style>
