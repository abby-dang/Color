import { useState, useEffect, useCallback } from 'react'
import { AuthContext } from './authContextObject'
import { getShopsOwned } from '../api/shopApi'
import { getTechShops } from '../api/techApi'

export function AuthProvider({ children }) {
    const [token, setToken] = useState(() => localStorage.getItem("token"))
    const [user, setUser] = useState(() => JSON.parse(localStorage.getItem("user")))
    const [shopsOwned, setShopsOwned] = useState([])
    const [shopsWorkedAt, setShopsWorkedAt] = useState([])
    //Starts true for a restored user so pages don't treat the empty lists as "no shops"
    const [shopsLoading, setShopsLoading] = useState(() => localStorage.getItem("user") !== null)
    const [shopsError, setShopsError] = useState(null)

    //Fetches both shop lists together so shopsLoading only clears once both are in
    const loadShops = useCallback(async () => {
        if (!user) return
        setShopsLoading(true)
        setShopsError(null)
        try {
            const [owned, workedAt] = await Promise.all([getShopsOwned(user.id), getTechShops()])
            setShopsOwned(owned)
            setShopsWorkedAt(workedAt)
        } catch (err) {
            setShopsError(err.message)
        } finally {
            setShopsLoading(false)
        }
    }, [user])

    //Runs on login and on page refresh, since user is restored from localStorage
    useEffect(() => {
        loadShops()
    }, [loadShops])

    const login = (data) => {
        //data is the response from loginUser: {id, email, token}
        localStorage.setItem("token", data.token)
        setToken(data.token)

        //The API sends snake_case; the frontend uses camelCase from here on
        const newUser = { id: data.user_id, email: data.email, firstName: data.first_name, lastName: data.last_name, phone: data.phone }
        localStorage.setItem("user", JSON.stringify(newUser))
        setUser(newUser)
        setShopsLoading(true)

    }

    const logout = () => {
        localStorage.removeItem("token")
        localStorage.removeItem("user")
        setToken(null)
        setUser(null)
        setShopsOwned([])
        setShopsWorkedAt([])
    }

    return (
        <AuthContext.Provider value={{ token, user, login, logout, shopsOwned, shopsWorkedAt, shopsLoading, shopsError, loadShops }}>
            {children}
        </AuthContext.Provider>
    )
}
