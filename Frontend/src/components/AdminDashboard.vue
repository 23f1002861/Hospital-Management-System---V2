<script setup>
import { ref, onMounted, watch } from 'vue'
import axios from 'axios'

const stats = ref({})
const doctors = ref([])
const patients = ref([])
const appointments = ref([])
const activeTab = ref('dashboard')
const showAddDoctorModal = ref(false)
const showEditDoctorModal = ref(false)
const showHistoryModal = ref(false)
const selectedPatientHistory = ref([])
const selectedPatientName = ref('')
const departments = ref([])
const searchQuery = ref('')
const searchType = ref('doctor')
const searchResults = ref([])

const newDoctor = ref({
  username: '',
  email: '',
  password: '',
  specialization: '',
  department_name: ''
})

const editDoctorData = ref({})

onMounted(async () => {
  await fetchStats()
  await fetchDoctors()
  await fetchPatients()
  await fetchAppointments()
  await fetchDepartments()
})

const fetchStats = async () => {
  const res = await axios.get('http://localhost:5000/api/admin/dashboard/stats')
  stats.value = res.data
}

const fetchDoctors = async () => {
  const res = await axios.get('http://localhost:5000/api/admin/doctors')
  doctors.value = res.data
}

const fetchPatients = async () => {
  const res = await axios.get('http://localhost:5000/api/admin/patients')
  patients.value = res.data
}

const fetchAppointments = async () => {
  const res = await axios.get('http://localhost:5000/api/admin/appointments')
  appointments.value = res.data
}

const fetchDepartments = async () => {
  const res = await axios.get('http://localhost:5000/api/departments')
  departments.value = res.data
}

const addDoctor = async () => {
  try {
    await axios.post('http://localhost:5000/api/admin/doctors', newDoctor.value)
    showAddDoctorModal.value = false
    await fetchDoctors()
    await fetchStats()
    newDoctor.value = { username: '', email: '', password: '', specialization: '', department_name: '' }
  } catch (error) {
    alert(error.response?.data?.error || 'Failed to add doctor')
  }
}

const openEditDoctor = (doctor) => {
  editDoctorData.value = { 
    ...doctor,
    department_name: doctor.department_name // Pre-fill with current name
  }
  showEditDoctorModal.value = true
}

const updateDoctor = async () => {
  try {
    await axios.put(`http://localhost:5000/api/admin/doctors/${editDoctorData.value.id}`, editDoctorData.value)
    showEditDoctorModal.value = false
    await fetchDoctors()
  } catch (error) {
    alert('Failed to update doctor')
  }
}

const deleteDoctor = async (id) => {
  if (confirm('Are you sure?')) {
    await axios.delete(`http://localhost:5000/api/admin/doctors/${id}`)
    await fetchDoctors()
    await fetchStats()
  }
}

const deletePatient = async (id) => {
  if (confirm('Are you sure? This will delete the patient and all their history.')) {
    await axios.delete(`http://localhost:5000/api/admin/patients/${id}`)
    await fetchPatients()
    await fetchStats()
  }
}

const deleteAppointment = async (id) => {
  if (confirm('Are you sure you want to delete this appointment?')) {
    try {
      await axios.delete(`http://localhost:5000/api/admin/appointments/${id}`)
      await fetchAppointments()
      await fetchStats()
    } catch (error) {
      alert('Failed to delete appointment')
    }
  }
}

const viewPatientHistory = async (patientId, patientName) => {
  try {
    const res = await axios.get(`http://localhost:5000/api/admin/patients/${patientId}/history`)
    selectedPatientHistory.value = res.data
    selectedPatientName.value = patientName
    showHistoryModal.value = true
  } catch (error) {
    alert('Failed to fetch history')
  }
}

const handleSearch = async () => {
  if (!searchQuery.value) {
    searchResults.value = []
    return
  }
  try {
    const res = await axios.get(`http://localhost:5000/api/admin/search?type=${searchType.value}&query=${searchQuery.value}`)
    searchResults.value = res.data
  } catch (error) {
    console.error(error)
  }
}

watch([searchQuery, searchType], handleSearch)
</script>

<template>
  <div>
    <h2 class="mb-4">Admin Dashboard</h2>
    
    <ul class="nav nav-tabs mb-4">
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'dashboard' }" href="#" @click.prevent="activeTab = 'dashboard'">Overview</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'doctors' }" href="#" @click.prevent="activeTab = 'doctors'">Doctors</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'patients' }" href="#" @click.prevent="activeTab = 'patients'">Patients</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'appointments' }" href="#" @click.prevent="activeTab = 'appointments'">Appointments</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{ active: activeTab === 'search' }" href="#" @click.prevent="activeTab = 'search'">Search</a>
      </li>
    </ul>

    <!-- Dashboard Tab -->
    <div v-if="activeTab === 'dashboard'">
      <div class="row">
        <div class="col-md-4">
          <div class="card bg-primary text-white mb-3">
            <div class="card-body">
              <h5>Total Doctors</h5>
              <h2>{{ stats.total_doctors }}</h2>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card bg-success text-white mb-3">
            <div class="card-body">
              <h5>Total Patients</h5>
              <h2>{{ stats.total_patients }}</h2>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card bg-info text-white mb-3">
            <div class="card-body">
              <h5>Total Appointments</h5>
              <h2>{{ stats.total_appointments }}</h2>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Doctors Tab -->
    <div v-if="activeTab === 'doctors'">
      <button class="btn btn-primary mb-3" @click="showAddDoctorModal = !showAddDoctorModal">Add New Doctor</button>
      
      <!-- Add Modal -->
      <div v-if="showAddDoctorModal" class="card mb-3 border-primary">
        <div class="card-header bg-primary text-white">Add Doctor</div>
        <div class="card-body">
          <form @submit.prevent="addDoctor">
            <div class="row">
              <div class="col-md-6 mb-2">
                <input v-model="newDoctor.username" placeholder="Username" class="form-control" required>
              </div>
              <div class="col-md-6 mb-2">
                <input v-model="newDoctor.email" placeholder="Email" type="email" class="form-control" required>
              </div>
              <div class="col-md-6 mb-2">
                <input v-model="newDoctor.password" placeholder="Password" type="password" class="form-control" required>
              </div>
              <div class="col-md-6 mb-2">
                <input v-model="newDoctor.specialization" placeholder="Specialization" class="form-control" required>
              </div>
              <div class="col-md-6 mb-2">
                <input v-model="newDoctor.department_name" placeholder="Department Name" class="form-control" required>
              </div>
            </div>
            <button type="submit" class="btn btn-success">Save</button>
            <button type="button" class="btn btn-secondary ms-2" @click="showAddDoctorModal = false">Cancel</button>
          </form>
        </div>
      </div>

      <!-- Edit Modal -->
      <div v-if="showEditDoctorModal" class="card mb-3 border-warning">
        <div class="card-header bg-warning">Edit Doctor</div>
        <div class="card-body">
          <form @submit.prevent="updateDoctor">
            <div class="row">
              <div class="col-md-6 mb-2">
                <input v-model="editDoctorData.specialization" placeholder="Specialization" class="form-control" required>
              </div>
              <div class="col-md-6 mb-2">
                <input v-model="editDoctorData.department_name" placeholder="Department Name" class="form-control" required>
              </div>
            </div>
            <button type="submit" class="btn btn-success">Update</button>
            <button type="button" class="btn btn-secondary ms-2" @click="showEditDoctorModal = false">Cancel</button>
          </form>
        </div>
      </div>

      <table class="table table-striped">
        <thead>
          <tr>
            <th>Name</th>
            <th>Specialization</th>
            <th>Department</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="doc in doctors" :key="doc.id">
            <td>{{ doc.username }}</td>
            <td>{{ doc.specialization }}</td>
            <td>{{ doc.department_name }}</td>
            <td>
              <button class="btn btn-warning btn-sm me-2" @click="openEditDoctor(doc)">Edit</button>
              <button class="btn btn-danger btn-sm" @click="deleteDoctor(doc.id)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Patients Tab -->
    <div v-if="activeTab === 'patients'">
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Name</th>
            <th>Age</th>
            <th>Gender</th>
            <th>Contact</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="pat in patients" :key="pat.id">
            <td>{{ pat.full_name }}</td>
            <td>{{ pat.age }}</td>
            <td>{{ pat.gender }}</td>
            <td>{{ pat.contact_number }}</td>
            <td>
              <button class="btn btn-info btn-sm me-2" @click="viewPatientHistory(pat.id, pat.full_name)">History</button>
              <button class="btn btn-danger btn-sm" @click="deletePatient(pat.id)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Appointments Tab -->
    <div v-if="activeTab === 'appointments'">
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Date</th>
            <th>Time</th>
            <th>Patient</th>
            <th>Doctor</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="apt in appointments" :key="apt.id">
            <td>{{ apt.date }}</td>
            <td>{{ apt.time }}</td>
            <td>{{ apt.patient_name }}</td>
            <td>{{ apt.doctor_name }}</td>
            <td>
              <span :class="{'badge bg-success': apt.status === 'completed', 'badge bg-warning': apt.status === 'scheduled', 'badge bg-danger': apt.status === 'cancelled'}">
                {{ apt.status }}
              </span>
            </td>
            <td>
              <button class="btn btn-info btn-sm me-2" @click="viewPatientHistory(apt.patient_id, apt.patient_name)">History</button>
              <button class="btn btn-danger btn-sm" @click="deleteAppointment(apt.id)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Search Tab -->
    <div v-if="activeTab === 'search'">
      <div class="row mb-3">
        <div class="col-md-3">
          <select v-model="searchType" class="form-select">
            <option value="doctor">Doctor</option>
            <option value="patient">Patient</option>
          </select>
        </div>
        <div class="col-md-9">
          <input v-model="searchQuery" class="form-control" placeholder="Search by name, specialization, etc...">
        </div>
      </div>

      <div v-if="searchResults.length > 0">
        <h5>Results</h5>
        <table class="table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="res in searchResults" :key="res.id">
              <td>{{ res.username || res.full_name }}</td>
              <td>
                <span v-if="searchType === 'doctor'">{{ res.specialization }} - {{ res.department_name }}</span>
                <span v-if="searchType === 'patient'">Age: {{ res.age }}, Contact: {{ res.contact_number }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else-if="searchQuery" class="text-muted">
        No results found.
      </div>
    </div>

  <!-- History Modal -->
  <div v-if="showHistoryModal" class="modal d-block" style="background: rgba(0,0,0,0.5)">
    <div class="modal-dialog modal-lg">
      <div class="modal-content">
        <div class="modal-header">
          <h5 class="modal-title">Treatment History - {{ selectedPatientName }}</h5>
          <button type="button" class="btn-close" @click="showHistoryModal = false"></button>
        </div>
        <div class="modal-body">
          <div v-if="selectedPatientHistory.length === 0" class="text-center">
            <p>No treatment history found.</p>
          </div>
          <table v-else class="table table-bordered">
            <thead>
              <tr>
                <th>Date</th>
                <th>Doctor</th>
                <th>Diagnosis</th>
                <th>Prescription</th>
                <th>Notes</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in selectedPatientHistory" :key="record.appointment_id">
                <td>{{ record.date }}</td>
                <td>Dr. {{ record.doctor_name }} ({{ record.specialization }})</td>
                <td>{{ record.diagnosis || '-' }}</td>
                <td>{{ record.prescription || '-' }}</td>
                <td>{{ record.notes || '-' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  </div>
</template>
