<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useRouter } from 'vue-router'

const username = ref('')
const password = ref('')
const error = ref('')
const authStore = useAuthStore()
const router = useRouter()

const handleLogin = async () => {
  error.value = ''
  const success = await authStore.login(username.value, password.value)
  
  if (success) {
    if (authStore.isAdmin) router.push('/admin')
    else if (authStore.isDoctor) router.push('/doctor')
    else if (authStore.isPatient) router.push('/patient')
  } else {
    error.value = 'Invalid username or password'
  }
}
</script>

<template>
  <div class="row justify-content-center">
    <div class="col-md-6 col-lg-4">
      <div class="card shadow-sm">
        <div class="card-body">
          <h3 class="text-center mb-4">Login</h3>
          <div v-if="error" class="alert alert-danger">{{ error }}</div>
          <form @submit.prevent="handleLogin">
            <div class="mb-3">
              <label class="form-label">Username</label>
              <input v-model="username" type="text" class="form-control" required>
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input v-model="password" type="password" class="form-control" required>
            </div>
            <button type="submit" class="btn btn-primary w-100">Login</button>
          </form>
          <div class="mt-3 text-center">
            <router-link to="/register">Don't have an account? Register</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>