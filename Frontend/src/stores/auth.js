import { defineStore } from 'pinia'
import axios from 'axios'

export const useAuthStore = defineStore('auth', {
    state: () => ({
        token: localStorage.getItem('token') || null,
        user: JSON.parse(localStorage.getItem('user')) || null,
        role: localStorage.getItem('role') || null
    }),
    getters: {
        isAuthenticated: (state) => !!state.token,
        isAdmin: (state) => state.role === 'admin',
        isDoctor: (state) => state.role === 'doctor',
        isPatient: (state) => state.role === 'patient'
    },
    actions: {
        async login(username, password) {
            try {
                const response = await axios.post('http://localhost:5000/api/login', {
                    username,
                    password
                })

                const { access_token, role, ...userData } = response.data

                this.token = access_token
                this.role = role
                this.user = userData

                localStorage.setItem('token', access_token)
                localStorage.setItem('role', role)
                localStorage.setItem('user', JSON.stringify(userData))

                axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

                return true
            } catch (error) {
                console.error('Login failed', error)
                return false
            }
        },
        logout() {
            this.token = null
            this.user = null
            this.role = null

            localStorage.removeItem('token')
            localStorage.removeItem('role')
            localStorage.removeItem('user')

            delete axios.defaults.headers.common['Authorization']
        }
    }
})
