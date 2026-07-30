<template>
  <div class="scale-bar">
    <div class="scale-bar-line"></div>
    <span>Scale: TBD</span>
  </div>
</template>

<script>
export default {
  name: "ScaleOverlay",
};
</script>

<style scoped>
.scale-bar {
  position: absolute;
  right: 16px;
  bottom: 16px;
  /* OpenSeaDragon was initialising the scale bar beneath the viewer, so setting the z-index to a higher 
  number will ensure the scale bar remains on top of the viewer. */
  z-index: 100;
  background: rgba(0, 0, 0, 0.55);
  padding: 8px 14px;
  border-radius: 6px;
  color: #fff;
  font-size: 1.4em;
  text-align: center;
}

.scale-bar-line {
  width: 200px;
  height: 6px;
  background: #fff;
  margin-bottom: 4px;
}
</style>
