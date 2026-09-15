<template>
  <a
    class="uk-button"
    :class="[
      isDisabled ? 'uk-button-disabled' : '',
      buttonPrimary ? 'uk-button-primary' : 'uk-button-default',
    ]"
    :href="url"
    :download="download"
  >
    {{ buttonLabel }}</a
  >
</template>

<script>
export default {
  name: "EndpointButton",

  props: {
    buttonPrimary: {
      type: Boolean,
      required: false,
      default: true,
    },
    url: {
      type: String,
      required: true,
    },
    isDisabled: {
      type: Boolean,
      required: false,
      default: false,
    },
    /**
     * Name suggestion for downloading.
     *
     * Use an empty string to download for no name suggestion
     * Use null to not set the download flag.
     *
     * Note browsers sometimes ignore this name!
     */
    download: {
      type: [String, null],
      default: "",
    },
    buttonLabel: {
      type: String,
      required: false,
      default: "Download File",
    },
  },
};
</script>

<style lang="less" scoped>
@import url("../../assets/less/variables.less");

a.uk-button-disabled {
  pointer-events: none;
}
</style>
