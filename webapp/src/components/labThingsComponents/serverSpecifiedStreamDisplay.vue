<template>
  <stream-display
    :stream-id="streamDisplayData.stream_id"
    class="server-specified-stream-display"
  />
</template>

<script>
import StreamDisplay from "@/components/tabContentComponents/streamContent.vue";

export default {
  name: "ServerSpecifiedStreamDisplay",
  components: {
    StreamDisplay,
  },
  props: {
    streamDisplayData: {
      type: Object,
      required: true,
    },
  },
};
</script>

<style lang="less"></style>
