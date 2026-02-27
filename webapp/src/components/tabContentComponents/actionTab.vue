<template>
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div class="side-bar uk-padding-small">
      <div v-show="!taskStarted" ref="slideScanView" class="uk-padding-small">
        <slot name="controls"></slot>
      </div>
      <div v-show="taskStarted">
        <slot name="task-info"></slot>
      </div>
    </div>
    <div class="main-view uk-width-expand uk-height-1-1">
      <slot></slot>
    </div>
  </div>
</template>

<script>
export default {
  name: "ActionTab",

  props: {
    taskStarted: {
      type: Boolean,
      required: true,
    },
  },
};
</script>

<style scoped>
.side-bar {
  width: 33%;
}
</style>
