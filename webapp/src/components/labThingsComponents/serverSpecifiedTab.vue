<template>
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div v-if="elements.length" class="control-component">
      <server-specified-interface :elements="elements" />
    </div>
    <div class="view-component uk-width-expand">
      <iframe v-if="iframeUrl" class="tab-iframe" :src="iframeSrc" :title="`${thing} view`" />
      <streamDisplay v-else :stream-id="setStreamId" />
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
      iframeUrl: null,
      loading: true,
      error: null,
    };
  },

  computed: {
    iframeSrc() {
      if (!this.iframeUrl) return null;
      const apiBase = new URL(`${this.baseUri.replace(/\/$/, "")}/`, window.location.href);
      return new URL(this.iframeUrl, apiBase).href;
    },
  },

  watch: {
    thing: {
      immediate: true,

      async handler(newThing) {
        this.loading = true;
        this.error = null;

        try {
          const tabUI = await this.getThingEndpoint(newThing, "tab_ui");
          if (!tabUI) throw new Error(`Could not load the tab UI for ${newThing}.`);
          // Existing Things may still return a bare array of sidebar elements.
          this.elements = Array.isArray(tabUI) ? tabUI : (tabUI.elements ?? []);
          this.iframeUrl = Array.isArray(tabUI) ? null : (tabUI.iframe_url ?? null);
        } catch (error) {
          this.error = error;
          this.elements = [];
          this.iframeUrl = null;
        } finally {
          this.loading = false;
        }
      },
    },
  },
};
</script>

<style scoped lang="less">
.tab-iframe {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
}
</style>
