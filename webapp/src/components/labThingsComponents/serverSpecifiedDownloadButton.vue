<template>
  <download-button
    :id="`download-button-${buttonData.buttonLabel}`"
    :api-call="buttonData.api_call"
    :button-primary="buttonData.button_primary"
    :is-disabled="buttonData.disabled"
    :button-label="buttonData.button_label"
    :filename="buttonData.filename"
  />
</template>

<script>
import DownloadButton from "./downloadButton.vue";

// Export main app
export default {
  name: "ServerSpecifiedDownloadButton",

  components: {
    DownloadButton,
  },

  props: {
    buttonData: {
      type: Object,
      required: true,
    },
  },
};
</script>

<style lang="less"></style>
