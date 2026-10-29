<template>
  <!-- Grid managing tab content -->
  <div id="about-view" class="uk-height-1-1 view-component">
    <div id="about-status-section" class="uk-padding-small">
      <statusPane id="about-status-pane" class="uk-width-large" />
    </div>
    <div id="about-intended-use-section" class="uk-padding-small">
      <h2 id="about-intended-use-title">Intended use</h2>
      <p id="about-intended-use-description">
        The OpenFlexure system, including hardware, software and peripherals, is intended solely for
        research, educational, training, and non-clinical use.<br />The OpenFlexure Microscope is
        not a certified medical device, and any use outside the stated intended purpose is the sole
        responsibility of the user.
      </p>
    </div>
    <div id="about-links-section" class="uk-padding-small">
      <h2 id="about-links-title">Links</h2>
      <ul id="about-links-list">
        <li>
          <a
            id="about-link-community-support"
            class="uk-link"
            target="_blank"
            href="https://openflexure.discourse.group/"
          >
            Help and community support - OpenFlexure Forum
          </a>
        </li>
        <li>
          <a
            id="about-link-report-issue"
            class="uk-link"
            target="_blank"
            href="https://gitlab.com/openflexure/openflexure-microscope-server/-/issues"
          >
            Report an issue
          </a>
        </li>
        <li>
          <a
            id="about-link-homepage"
            class="uk-link"
            target="_blank"
            href="https://openflexure.org"
          >
            OpenFlexure Homepage
          </a>
        </li>
      </ul>
    </div>
  </div>
</template>

<script>
import statusPane from "./aboutComponents/statusPane.vue";

export default {
  name: "AboutContent",

  components: {
    statusPane,
  },
};
</script>
