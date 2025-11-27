<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'

const formData = ref({
  username: '',
  email: '',
  password: '',
  full_name: '',
  age: '',
  gender: 'Male',
  contact_number: '',
  address: ''
})

const error = ref('')
const router = useRouter()

const handleRegister = async () => {
  try {
    await axios.post('http://localhost:5000/api/register', formData.value)
    router.push('/login')
  } catch (err) {
    error.value = err.response?.data?.error || 'Registration failed'
  }
}
</script>

<template>
  <div class="row justify-content-center">
    <div class="col-md-8 col-lg-6">
      <div class="card shadow-sm">
        <div class="card-body">
          <h3 class="text-center mb-4">Patient Registration</h3>
          <div v-if="error" class="alert alert-danger">{{ error }}</div>
          <form @submit.prevent="handleRegister">
            <div class="row">
              <div class="col-md-6 mb-3">
                <label class="form-label">Username</label>
                <input v-model="formData.username" type="text" class="form-control" required>
              </div>
              <div class="col-md-6 mb-3">
                <label class="form-label">Email</label>
                <input v-model="formData.email" type="email" class="form-control" required>
              </div>
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input v-model="formData.password" type="password" class="form-control" required>
            </div>
            <div class="mb-3">
              <label class="form-label">Full Name</label>
              <input v-model="formData.full_name" type="text" class="form-control" required>
            </div>
            <div class="row">
              <div class="col-md-4 mb-3">
                <label class="form-label">Age</label>
                <input v-model="formData.age" type="number" class="form-control" required>
              </div>
              <div class="col-md-4 mb-3">
                <label class="form-label">Gender</label>
                <select v-model="formData.gender" class="form-select">
                  <option>Male</option>
                  <option>Female</option>
                  <option>Other</option>
                </select>
              </div>
              <div class="col-md-4 mb-3">
                <label class="form-label">Contact</label>
                <input v-model="formData.contact_number" type="text" class="form-control" required>
              </div>
            </div>
            <div class="mb-3">
              <label class="form-label">Address</label>
              <textarea v-model="formData.address" class="form-control"></textarea>
            </div>
            <button type="submit" class="btn btn-primary w-100">Register</button>
          </form>
          <div class="mt-3 text-center">
            <router-link to="/login">Already have an account? Login</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
