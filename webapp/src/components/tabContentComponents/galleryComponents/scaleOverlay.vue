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
  background: rgba(0, 0, 0, 0.55);
  padding: 4px 8px;
  border-radius: 4px;
  color: #fff;
  font-size: 0.8em;
  text-align: center;
}

.scale-bar-line {
  width: 120px;
  height: 4px;
  background: #fff;
  margin-bottom: 2px;
}
</style>
