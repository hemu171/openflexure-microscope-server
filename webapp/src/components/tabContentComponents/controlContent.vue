<template>
  <ResizableSidebar storage-key="controlContentSidebar">
    <paneControl />

    <template #content>
      <streamDisplay :stream-id="setStreamId" />
    </template>
  </ResizableSidebar>
</template>

<script>
import paneControl from "./controlComponents/paneControl.vue";
import streamDisplay from "./streamContent.vue";
import ResizableSidebar from "../genericComponents/resizableSidebar.vue";

export default {
  name: "ControlContent",

  components: {
    paneControl,
    streamDisplay,
    ResizableSidebar,
  },

  data() {
    return {
      setStreamId: this.$options.name,
    };
  },
};
</script>
