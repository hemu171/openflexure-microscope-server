<template>
  <div
    v-if="tabSpec === 'sidebar'"
    uk-grid
    class="uk-height-1-1 uk-margin-remove uk-padding-remove"
  >
    <div class="control-component">
      <server-specified-interface :elements="elements_sidebar" />
    </div>
    <div class="view-component uk-width-expand uk-flex uk-flex-column">
      <streamDisplay
        v-if="elements_main?.element_type === 'stream_display'"
        :stream-id="setStreamId"
      />
      <server-specified-interface v-else :elements="elements_main" />
    </div>
  </div>
  <div v-else class="uk-height-1-1 uk-margin-remove uk-padding-remove uk-flex uk-flex-column">
    <streamDisplay v-if="elements?.element_type === 'stream_display'" :stream-id="setStreamId" />
    <server-specified-interface v-else :elements="elements" />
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
      tabSpec: "plain",
      elements_sidebar: [],
      elements_main: [],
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
          const tabSpec = await this.getThingEndpoint(newThing, "tab_ui");
          this.tabSpec = tabSpec?.tab_spec ?? "plain";
          this.elements_sidebar = tabSpec?.ui_elements_sidebar ?? [];
          this.elements_main = tabSpec?.ui_elements_main ?? [];
          this.elements = tabSpec?.ui_elements ?? [];
        } catch (error) {
          this.error = error;
          this.tabSpec = "plain";
          this.elements_sidebar = [];
          this.elements_main = [];
          this.elements = [];
        } finally {
          this.loading = false;
        }
      },
    },
  },
};
</script>

<style lang="less" scoped></style>
