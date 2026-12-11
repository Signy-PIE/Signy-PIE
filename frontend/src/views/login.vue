<template>
  <div class="login-container page-container">
    <div class="login-header page-header">
      <TitleLogoBlock />
    </div>
    <h2 class="login-title">Connexion</h2>

    <div class="content-container">
      <form class="login-form" @submit.prevent="handleSubmit">
        <div class="field">
          <label for="email">Email</label>
          <input id="email" v-model="email" type="email" required :disabled="authStore.isLoading" />
        </div>

        <div class="field">
          <label for="password">Mot de passe</label>
          <input
            id="password"
            v-model="password"
            type="password"
            required
            :disabled="authStore.isLoading"
          />
        </div>

        <div v-if="errorMessage" class="error-message">{{ errorMessage }}</div>

        <div class="buttons">
          <!-- native-type="submit": the browser checks the fields, then the form calls handleSubmit -->
          <BigButton type="primary" native-type="submit" :disabled="authStore.isLoading">
            {{ authStore.isLoading ? "Connexion..." : "Se connecter" }}
          </BigButton>
          <BigButton type="secondary" :disabled="authStore.isLoading" @click="goToSignUp">
            Créer un compte
          </BigButton>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue"
import { useRoute, useRouter } from "vue-router"
import BigButton from "@/components/buttons/bigButton.vue"
import TitleLogoBlock from "@/components/titleLogoBlock.vue"
import { useAuthStore } from "@/stores/auth"

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const email = ref("")
const password = ref("")
const errorMessage = ref("")

async function handleSubmit() {
  if (authStore.isLoading) {
    return
  }

  errorMessage.value = ""

  try {
    await authStore.login({ email: email.value, password: password.value })

    const redirect = route.query.redirect
    if (typeof redirect === "string" && redirect.startsWith("/")) {
      await router.push(redirect)
      return
    }

    await router.push({ name: "profile" })
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : "Identifiants invalides."
  }
}

function goToSignUp() {
  void router.push({ name: "profile" })
}
</script>

<style scoped>
/* Title and form share the same centered width, so the fields don't run edge to edge on phones */
.login-title {
  position: relative;
  z-index: 2;
  flex-shrink: 0;
  width: 90%;
  max-width: 300px;
  margin: 0 auto 20px;
  background: var(--color-lightyellow);
}

.login-form {
  width: 90%;
  max-width: 300px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 15px;

  .field {
    display: flex;
    flex-direction: column;
    gap: 5px;

    label {
      font-size: var(--font-size-h);
      font-weight: bold;
      color: var(--color-darkpurple);
    }
  }

  .error-message {
    color: #d43d3d;
    font-size: 14px;
    text-align: center;
  }

  /* Space between the two buttons; they go one under the other if the screen is too narrow */
  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 10px;
  }
}

.buttons :deep(.button) {
  flex: 1 1 160px;
}
</style>
