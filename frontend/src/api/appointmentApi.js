const BASE_URL = "http://localhost:8000/api"
const authHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem("token")}` })
const getErrorMessage = (data, fallback) => data.error || data.Error || fallback

export const fetchTodayAppointments = async (shopId, date) => {

    const response = await fetch(`${BASE_URL}/shops/${shopId}/appointments/get/day/?day=${date}`, {
        method: "GET",
        headers: authHeaders(),
    })

    if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, "Failed to fetch today's appointments"))
    }
    return response.json()
}
//Creates an appointment and its services (POST /shops/<shopId>/appointments/create/).
//appointment: { client_id, date: "YYYY-MM-DD", time: "HH:MM", services: [{ service_id, tech_id }], notes, status }
//tech_id can be null to leave a service for the queue; status defaults to "pending" on the backend
export const createAppointment = async (shopId, appointment) => {

    const response = await fetch(`${BASE_URL}/shops/${shopId}/appointments/create/`, {
        method: "POST",
        headers: { ...authHeaders(), "Content-Type": "application/json" },
        body: JSON.stringify(appointment),
    })

    if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, "Failed to create appointment"))
    }
    return response.json()
}
