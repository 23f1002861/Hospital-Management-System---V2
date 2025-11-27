<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const dashboardData = ref({})
const history = ref([])
const doctors = ref([])
const activeTab = ref('dashboard')
const booking = ref({
  doctor_id: '',
  date: '',
  time: ''
})
const profile = ref({})
const doctorSearch = ref('')
const selectedDepartment = ref('')
const departments = ref([])
const showAvailabilityModal = ref(false)
const doctorAvailability = ref([])
const selectedDoctorName = ref('')

onMounted(async () => {
  await fetchDashboard()
  await fetchHistory()
  await fetchDoctors()
  await fetchProfile()
  await fetchDepartments()
})

const fetchDashboard = async () => {
  const res = await axios.get('http://localhost:5000/api/patient/dashboard')
  dashboardData.value = res.data
}

const fetchHistory = async () => {
  const res = await axios.get('http://localhost:5000/api/patient/appointments/history')
  history.value = res.data
}

const fetchDoctors = async () => {
  const res = await axios.get('http://localhost:5000/api/patient/doctors')
  doctors.value = res.data
}

const fetchProfile = async () => {
  const res = await axios.get('http://localhost:5000/api/me')
  profile.value = res.data
}

const fetchDepartments = async () => {
  const res = await axios.get('http://localhost:5000/api/departments')
  departments.value = res.data
}

const filteredDoctors = computed(() => {
  return doctors.value.filter(doc => {
    const matchesName = doc.username.toLowerCase().includes(doctorSearch.value.toLowerCase()) || 
                        doc.specialization.toLowerCase().includes(doctorSearch.value.toLowerCase())
    const matchesDept = selectedDepartment.value ? doc.department_id === selectedDepartment.value : true
    return matchesName && matchesDept
  })
})

const validDepartments = computed(() => {
  return departments.value.filter(dept => dept.doctor_count > 0)
})

const bookAppointment = async () => {
  try {
    await axios.post('http://localhost:5000/api/patient/appointments', booking.value)
    alert('Appointment booked!')
    booking.value = { doctor_id: '', date: '', time: '' }
    await fetchDashboard()
  } catch (error) {
    alert(error.response?.data?.error || 'Booking failed')
  }
}

const cancelAppointment = async (id) => {
  if (confirm('Cancel appointment?')) {
    await axios.put(`http://localhost:5000/api/patient/appointments/${id}/cancel`)
    await fetchDashboard()
  }
}

const rescheduleAppointment = async (id) => {
  const date = prompt('Enter new date (YYYY-MM-DD):')
  const time = prompt('Enter new time (HH:MM):')
  
  if (date && time) {
    try {
      await axios.put(`http://localhost:5000/api/patient/appointments/${id}/reschedule`, {
        date, time
      })
      alert('Rescheduled successfully')
      await fetchDashboard()
    } catch (error) {
      alert(error.response?.data?.error || 'Reschedule failed')
    }
  }
}

const updateProfile = async () => {
  try {
    await axios.put('http://localhost:5000/api/patient/profile', profile.value)
    alert('Profile updated')
  } catch (error) {
    alert('Failed to update profile')
  }
}

const exportHistory = async () => {
  try {
    await axios.post('http://localhost:5000/api/patient/export')
    alert('Export started! Check your email.')
  } catch (error) {
    alert('Export failed')
  }
}

const checkAvailability = async () => {
  if (!booking.value.doctor_id) {
    alert('Please select a doctor first')
    return
  }
  
  try {
    const res = await axios.get(`http://localhost:5000/api/patient/doctors/${booking.value.doctor_id}/availability`)
    doctorAvailability.value = res.data
    
    // Find doctor name
    const doc = doctors.value.find(d => d.id === booking.value.doctor_id)
    selectedDoctorName.value = doc ? doc.username : 'Doctor'
    
    showAvailabilityModal.value = true
  } catch (error) {
    alert('Failed to fetch availability')
  }
}
</script>

<template>
  <div>
    <h2 class="mb-4">Patient Dashboard</h2>
    
    <ul class="nav nav-tabs mb-4">
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'dashboard' }" href="#" @click.prevent="activeTab = 'dashboard'">Overview</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'book' }" href="#" @click.prevent="activeTab = 'book'">Book Appointment</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'history' }" href="#" @click.prevent="activeTab = 'history'">History</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'profile' }" href="#" @click.prevent="activeTab = 'profile'">Profile</a>
      </li>
    </ul>

    <div v-if="activeTab === 'dashboard'">
      <div class="card mb-4">
        <div class="card-body">
          <h5>Welcome {{ dashboardData.full_name }}</h5>
          <button class="btn btn-outline-primary btn-sm" @click="exportHistory">Export History to CSV</button>
        </div>
      </div>

      <h4>Upcoming Appointments</h4>
      <table class="table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Time</th>
            <th>Doctor</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="apt in dashboardData.upcoming_appointments" :key="apt.id">
            <td>{{ apt.date }}</td>
            <td>{{ apt.time }}</td>
            <td>Dr. {{ apt.doctor_name }}</td>
            <td>
              <button class="btn btn-warning btn-sm me-2" @click="rescheduleAppointment(apt.id)">Reschedule</button>
              <button class="btn btn-danger btn-sm" @click="cancelAppointment(apt.id)">Cancel</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="activeTab === 'book'">
      <div class="card">
        <div class="card-body">
          <h5>Book New Appointment</h5>
          
          <div class="row mb-3">
            <div class="col-md-6">
              <select v-model="selectedDepartment" class="form-select">
                <option value="">All Departments</option>
                <option v-for="dept in validDepartments" :key="dept.id" :value="dept.id">{{ dept.name }}</option>
              </select>
            </div>
          </div>

          <form @submit.prevent="bookAppointment">
            <div class="mb-3">
              <label>Select Doctor</label>
              <select v-model="booking.doctor_id" class="form-select" required>
                <option v-for="doc in filteredDoctors" :key="doc.id" :value="doc.id">
                  Dr. {{ doc.username }} ({{ doc.specialization }})
                </option>
              </select>
              <button type="button" class="btn btn-info mt-2" @click="checkAvailability" :disabled="!booking.doctor_id">
                Check Availability
              </button>
            </div>
            <div class="mb-3">
              <label>Date</label>
              <input v-model="booking.date" type="date" class="form-control" required>
            </div>
            <div class="mb-3">
              <label>Time</label>
              <input v-model="booking.time" type="time" class="form-control" required>
            </div>
            <button type="submit" class="btn btn-primary">Book Now</button>
          </form>
        </div>
      </div>
    </div>

    <div v-if="activeTab === 'history'">
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Date</th>
            <th>Doctor</th>
            <th>Diagnosis</th>
            <th>Prescription</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="apt in history" :key="apt.id">
            <td>{{ apt.date }}</td>
            <td>Dr. {{ apt.doctor_name }}</td>
            <td>{{ apt.diagnosis || '-' }}</td>
            <td>{{ apt.prescription || '-' }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="activeTab === 'profile'">
      <div class="card">
        <div class="card-body">
          <h5>Edit Profile</h5>
          <form @submit.prevent="updateProfile">
            <div class="mb-3">
              <label>Full Name</label>
              <input v-model="profile.full_name" class="form-control">
            </div>
            <div class="mb-3">
              <label>Contact Number</label>
              <input v-model="profile.contact_number" class="form-control">
            </div>
            <div class="mb-3">
              <label>Address</label>
              <textarea v-model="profile.address" class="form-control"></textarea>
            </div>
            <button type="submit" class="btn btn-success">Update Profile</button>
          </form>
        </div>
      </div>
    </div>


  <!-- Availability Modal -->
  <div v-if="showAvailabilityModal" class="modal d-block" style="background: rgba(0,0,0,0.5)">
    <div class="modal-dialog">
      <div class="modal-content">
        <div class="modal-header">
          <h5 class="modal-title">Availability - Dr. {{ selectedDoctorName }}</h5>
          <button type="button" class="btn-close" @click="showAvailabilityModal = false"></button>
        </div>
        <div class="modal-body">
          <div v-if="doctorAvailability.length === 0" class="text-center">
            <p>No availability found for the next 7 days.</p>
          </div>
          <ul v-else class="list-group">
            <li v-for="(slot, index) in doctorAvailability" :key="index" class="list-group-item d-flex justify-content-between align-items-center">
              <div>
                <strong>{{ slot.date }}</strong><br>
                {{ slot.start_time }} - {{ slot.end_time }}
              </div>
              <span v-if="slot.is_booked" class="badge bg-danger">Booked</span>
              <span v-else class="badge bg-success">Available</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
  </div>
</template>
