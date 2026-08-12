<template>
  <stepTemplateWithStream>
    <div>
      <p><b>Focusing the illumination</b></p>
      <p>To adjust illumination focus:</p>
      <ul class="uk-list uk-list-bullet">
        <li>Loosen the thumbscrew on the condenser.</li>
        <li>
          Carefully move the condenser up and down slightly, until the stream below is as bright as
          possible.
        </li>
        <li>Tighten the thumbscrew.</li>
      </ul>
    </div>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
export default {
  name: "IlluminationFocusStep",

  components: {
    stepTemplateWithStream,
  },
};
</script>
<style scoped></style>
