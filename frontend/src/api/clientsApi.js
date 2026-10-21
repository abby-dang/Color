const BASE_URL = "http://localhost:8000/api"
const authHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem("token")}` })
const getErrorMessage = (data, fallback) => data.error || data.Error || fallback


//Searches a shop's clients by name, email or phone (GET /shops/<shopId>/clients/search/).
//Pass an AbortController's signal so a type-ahead can cancel the previous search while the user keeps typing
export const searchClients = async (shopId, search, limit = 10, signal) => {
    const params = new URLSearchParams({ q: search, limit })

    const response = await fetch(`${BASE_URL}/shops/${shopId}/clients/search/name/?${params}`, {
        method: "GET",
        headers: authHeaders(),
        signal,
    })

    if (!response.ok) {
        const data = await response.json()
        throw new Error(getErrorMessage(data, "Failed to search clients"))
    }
    return response.json()
}
