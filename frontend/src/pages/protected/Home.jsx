import NavBar from '../../components/NavBar'
import {useAuth} from '../../context/useAuth'
import {getTimePeriod, toLocalDateString} from '../../utils/date'
import ShopCard from '../../components/ShopCard'
import WorkCard from '../../components/WorkCard'
import {getTechAttendanceCount} from '../../api/shopApi'
import {fetchTodayAppointments} from '../../api/appointmentApi'
import {useState, useEffect} from 'react'
import {useNavigate} from 'react-router-dom'
import './css/Home.css'
function Home() {
    const navigate = useNavigate()
    const { user, shopsOwned, shopsWorkedAt, shopsLoading } = useAuth()
    const firstName = user?.firstName ? user.firstName : "";
    const timePeriod = getTimePeriod(new Date());
    const [error, setError] = useState(null)
    //shopsOwned from AuthContext plus today's appointments and techs clocked in, for the ShopCards
    const [ownedCards, setOwnedCards] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        //AuthContext loads the shop lists; wait for them before adding today's details
        if (shopsLoading) return
        const today = toLocalDateString(new Date())

        Promise.all(
            shopsOwned.map((shop) =>
                Promise.all([
                    fetchTodayAppointments(shop.shop_id, today),
                    getTechAttendanceCount(shop.shop_id, today, shop.close_t),
                ]).then(([appointments, techs_clocked_in]) => ({ ...shop, appointments, techs_clocked_in }))
            )
        )
            .then(setOwnedCards)
            .catch((err) => setError(err.message))
            .finally(() => setLoading(false))
    }, [shopsOwned, shopsLoading])

    const handleOpenDashboard = async (shopId) => {
        navigate(`/dashboard/${shopId}`);
    }
    return(
        <div className="home">
            <NavBar />

            <div className="home-content">
                <h1>Good {timePeriod}, {firstName}</h1>
                <p>Pick a salon to get started.</p>
                <div className="home-shops-container">
                    <p>SALONS YOU OWN</p>
                    {loading ? (
                        <div className="home-loading" role="status">
                            <span className="home-loading__spinner" aria-hidden="true" />
                            <span>Loading your salons…</span>
                        </div>
                    ) : (
                        <div className="home-shops">
                            {ownedCards.map((shop) => (
                                <ShopCard
                                    key={shop.shop_id}
                                    shop = {shop}
                                    onOpenDashboard = {handleOpenDashboard}
                                />
                            ))}
                            <button type="button" className="home-add-salon">
                                <span className="home-add-salon__icon">
                                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                        strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                                        <path d="M12 5v14M5 12h14" />
                                    </svg>
                                </span>
                                Register salon
                            </button>
                        </div>
                    )}
                </div>
                <div className="home-shops-container">
                    <p>WHERE YOU WORK</p>    
                    {loading ? (
                        <div className="home-loading" role="status">
                            <span className="home-loading__spinner" aria-hidden="true" />
                            <span>Loading your salons…</span>
                        </div>
                    ) : shopsWorkedAt.length === 0 ? (
                        <div className="home-work-empty">
                            <span className="home-work-empty__icon">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                    <rect x="3" y="5" width="18" height="14" rx="2" />
                                    <path d="M3 7l9 6 9-6" />
                                </svg>
                            </span>
                            <div className="home-work-empty__text">
                                <h3 className="home-work-empty__title">You're not on staff at any salon yet</h3>
                                <p className="home-work-empty__details">When a salon owner adds you as a tech, you'll get an invite by email. Accept it and the salon shows up here.</p>
                            </div>
                        </div>
                    ) : (
                        <div className="home-work">
                            {shopsWorkedAt.map((shop) => (
                                <WorkCard key={shop.shop_id} work={shop} />
                            ))}
                        </div>
                    )}
                </div>
                
            </div>
        </div>
    )
}
export default Home;