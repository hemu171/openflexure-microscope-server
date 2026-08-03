<template>
  <ul uk-accordion="multiple: true">
    <li>
      <a
        class="uk-accordion-title"
        :class="{ 'ofm-highlighted-label': highlighted }"
        href="#"
      >
        {{ title }}
      </a>
      <div class="uk-accordion-content">
        <slot />
      </div>
    </li>
  </ul>
</template>
<script>
export default {
  name: "SimpleAccordion",

  props: {
    title: {
      type: String,
      required: true,
    },
    highlighted: {
      type: Boolean,
      default: false,
    },
  },
};
</script>

<style scoped>
.ofm-highlighted-label {
  font-weight: 900;
}
</style>