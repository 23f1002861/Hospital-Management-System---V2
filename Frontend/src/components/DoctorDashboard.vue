<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const dashboardData = ref({})
const appointments = ref([])
const availability = ref([])
const activeTab = ref('dashboard')
const showHistoryModal = ref(false)
const selectedPatientHistory = ref(null)

const newAvailability = ref({
  date: '',
  start_time: '',
  end_time: ''
})

onMounted(async () => {
  await fetchDashboard()
  await fetchAppointments()
  await fetchAvailability()
})

const fetchDashboard = async () => {
  const res = await axios.get('http://localhost:5000/api/doctor/dashboard')
  dashboardData.value = res.data
}

const fetchAppointments = async () => {
  const res = await axios.get('http://localhost:5000/api/doctor/appointments')
  appointments.value = res.data
}

const fetchAvailability = async () => {
  const res = await axios.get('http://localhost:5000/api/doctor/availability')
  availability.value = res.data
}

const completeAppointment = async (id) => {
  const diagnosis = prompt('Enter Diagnosis:')
  if (diagnosis) {
    const prescription = prompt('Enter Prescription (optional):')
    const notes = prompt('Enter Notes (optional):')
    
    await axios.post('http://localhost:5000/api/doctor/treatments', {
      appointment_id: id,
      diagnosis: diagnosis,
      prescription: prescription,
      notes: notes
    })
    await fetchAppointments()
    await fetchDashboard()
  }
}

const viewPatientHistory = async (patientId) => {
  try {
    const res = await axios.get(`http://localhost:5000/api/doctor/patients/${patientId}/history`)
    selectedPatientHistory.value = res.data
    showHistoryModal.value = true
  } catch (error) {
    alert('Failed to fetch history')
  }
}

const addAvailability = async () => {
  try {
    await axios.post('http://localhost:5000/api/doctor/availability', [{
      date: newAvailability.value.date,
      start_time: newAvailability.value.start_time,
      end_time: newAvailability.value.end_time,
      is_booked: false
    }])
    await fetchAvailability()
    newAvailability.value = { date: '', start_time: '', end_time: '' }
    alert('Availability added')
  } catch (error) {
    alert('Failed to add availability')
  }
}
</script>

<template>
  <div>
    <h2 class="mb-4">Doctor Dashboard</h2>
    
    <ul class="nav nav-tabs mb-4">
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'dashboard' }" href="#" @click.prevent="activeTab = 'dashboard'">Overview</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'appointments' }" href="#" @click.prevent="activeTab = 'appointments'">All Appointments</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'availability' }" href="#" @click.prevent="activeTab = 'availability'">Availability</a>
      </li>
    </ul>

    <div v-if="activeTab === 'dashboard'">
      <div class="row mb-4">
        <div class="col-md-6">
          <div class="card">
            <div class="card-body">
              <h5>Welcome Dr. {{ dashboardData.username }}</h5>
              <p>Specialization: {{ dashboardData.specialization }}</p>
              <p>Total Patients: {{ dashboardData.total_patients }}</p>
            </div>
          </div>
        </div>
      </div>

      <h4>Upcoming Appointments</h4>
      <table class="table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Time</th>
            <th>Patient</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="apt in dashboardData.upcoming_appointments" :key="apt.id">
            <td>{{ apt.date }}</td>
            <td>{{ apt.time }}</td>
            <td>
              <a href="#" @click.prevent="viewPatientHistory(apt.patient_id)">{{ apt.patient_name }}</a>
            </td>
            <td>
              <button class="btn btn-primary btn-sm" @click="completeAppointment(apt.id)">Complete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="activeTab === 'appointments'">
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Date</th>
            <th>Time</th>
            <th>Patient</th>
            <th>Status</th>
            <th>Treatment</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="apt in appointments" :key="apt.id">
            <td>{{ apt.date }}</td>
            <td>{{ apt.time }}</td>
            <td>
              <a href="#" @click.prevent="viewPatientHistory(apt.patient_id)">{{ apt.patient_name }}</a>
            </td>
            <td>
              <span :class="{'badge bg-success': apt.status === 'completed', 'badge bg-warning': apt.status === 'scheduled', 'badge bg-danger': apt.status === 'cancelled'}">
                {{ apt.status }}
              </span>
            </td>
            <td>
              <span v-if="apt.has_treatment" class="badge bg-info">Added</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="activeTab === 'availability'">
      <div class="card mb-4">
        <div class="card-body">
          <h5>Set Availability</h5>
          <form @submit.prevent="addAvailability" class="row g-3">
            <div class="col-md-4">
              <label class="form-label">Date</label>
              <input v-model="newAvailability.date" type="date" class="form-control" required>
            </div>
            <div class="col-md-3">
              <label class="form-label">Start Time</label>
              <input v-model="newAvailability.start_time" type="time" class="form-control" required>
            </div>
            <div class="col-md-3">
              <label class="form-label">End Time</label>
              <input v-model="newAvailability.end_time" type="time" class="form-control" required>
            </div>
            <div class="col-md-2 d-flex align-items-end">
              <button type="submit" class="btn btn-primary w-100">Add</button>
            </div>
          </form>
        </div>
      </div>

      <h5>Current Availability (Next 7 Days)</h5>
      <table class="table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Start</th>
            <th>End</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="av in availability" :key="av.id">
            <td>{{ av.date }}</td>
            <td>{{ av.start_time }}</td>
            <td>{{ av.end_time }}</td>
            <td>
              <span v-if="av.is_booked" class="badge bg-danger">Booked</span>
              <span v-else class="badge bg-success">Available</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- History Modal -->
    <div v-if="showHistoryModal" class="modal d-block" style="background: rgba(0,0,0,0.5)">
      <div class="modal-dialog modal-lg">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Patient History: {{ selectedPatientHistory?.patient_name }}</h5>
            <button type="button" class="btn-close" @click="showHistoryModal = false"></button>
          </div>
          <div class="modal-body">
            <div v-if="selectedPatientHistory?.treatment_history.length === 0">
              No previous history found.
            </div>
            <table v-else class="table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Diagnosis</th>
                  <th>Prescription</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="hist in selectedPatientHistory.treatment_history" :key="hist.appointment_id">
                  <td>{{ hist.date }}</td>
                  <td>{{ hist.diagnosis }}</td>
                  <td>{{ hist.prescription }}</td>
                  <td>{{ hist.notes }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
