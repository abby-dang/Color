const BASE_URL = "http://localhost:8000/api"
const authHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem("token")}` })
const getErrorMessage = (data, fallback) => data.error || data.Error || fallback

//Gets every service a shop offers (GET /shops/<shopId>/services/)
export const fetchShopServices = async (shopId) => {

    const response = await fetch(`${BASE_URL}/shops/${shopId}/services/`, {
        method: "GET",
        headers: authHeaders(),
    })

    if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, "Failed to fetch shop services"))
    }
    return response.json()
}
