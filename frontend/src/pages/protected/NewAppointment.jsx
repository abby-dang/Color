import {useAuth} from '../../context/useAuth';
import { useNavigate, useParams } from 'react-router-dom'
import { useState, useEffect } from 'react';
import NavMenu from '../../components/NavMenu';
import { searchClients } from '../../api/clientsApi';
import { fetchShopServices } from '../../api/shopServicesApi';
import DatePicker from 'react-datepicker';
import 'react-datepicker/dist/react-datepicker.css';
import './css/NewAppointment.css'
import { createAppointment } from '../../api/appointmentApi';
//duration comes from shop_services; show a number as minutes, anything else as it's stored
function formatDuration(duration) {
    return Number(duration) ? `${Number(duration)} min` : String(duration)
}

function NewAppointment() {
    const navigate = useNavigate()
    const {shopId} = useParams()
    const {shopsOwned} = useAuth()
    const [fields, setFields] = useState({
        clientId: null,
        clientFirstName: '',
        clientLastName: '',
        clientPhone: '',
        clientEmail: '',
        //A Date object from the date picker (null until one is picked)
        date: null,
        //A Date object from the time scroller; only its hours and minutes are used (null until one is picked)
        time: null,
        //Services added to the appointment: { key, service_id, name, duration, tech_id }.
        //key is unique per row because the same service can be added more than once (group bookings);
        //tech_id null means "Next available (queue)"
        services: [],
        notes: '',
        //Set when an existing client is picked from the name search; null means a new client
        clientId: null
    })
    //Results of the name search, and the query they were for
    const [clientMatches, setClientMatches] = useState({ query: '', results: [], error: null })
    //True after "New client" is clicked, so the list stays closed until the name changes
    const [matchesDismissed, setMatchesDismissed] = useState(false)
    //Everything the shop offers, for the "Add a service" dropdown
    const [shopServices, setShopServices] = useState([])
    const [servicesError, setServicesError] = useState(null)
    //The service_id chosen in the dropdown, as a string ('' = nothing chosen)
    const [pickedServiceId, setPickedServiceId] = useState('')
    const [error, setError] = useState("")

    useEffect(() => {
        fetchShopServices(shopId)
            .then(setShopServices)
            .catch((err) => setServicesError(err.message))
    }, [shopId])

    function handleSubmit(e) {
        e.preventDefault()
        // Handle form submission logic here
        if (fields.clientId === null && (!fields.clientFirstName || !fields.clientLastName)) {
            //TODO: call create new client API first, then create the appointment with the new client_id
            return
        }
        const appointment = {
            client_id: fields.clientId,
            date: fields.date?.toISOString().split('T')[0],
            time: fields.time?.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            services: fields.services.map((s) => ({ service_id: s.service_id, tech_id: s.tech_id })),
            notes: fields.notes,
        }
        
        createAppointment(shopId, appointment)
            .then(() => {
                // Handle successful appointment creation
            })
            .catch((err) => {
                setError(err.message)
            })
    }
    function handleAddService() {
        const service = shopServices.find((s) => String(s.service_id) === pickedServiceId)
        if (!service) return

        setFields({
            ...fields,
            services: [...fields.services, {
                key: crypto.randomUUID(),
                service_id: service.service_id,
                name: service.name,
                duration: service.duration,
                tech_id: null,
            }],
        })
        setPickedServiceId('')
    }

    function handleRemoveService(key) {
        setFields({...fields, services: fields.services.filter((s) => s.key !== key)})
    }

    const serviceCount = fields.services.length
        ? `${fields.services.length} ${fields.services.length === 1 ? 'service' : 'services'}` 
        : ''

    const nameQuery = `${fields.clientFirstName} ${fields.clientLastName}`.trim()

    //Search existing clients while the name is typed. Waits 250ms after the last keystroke,
    //and cancels the previous request so an older, slower response can't overwrite a newer one
    useEffect(() => {
        if (!nameQuery || fields.clientId) return

        const controller = new AbortController()
        const timer = setTimeout(() => {
            searchClients(shopId, nameQuery, 5, controller.signal)
                .then((results) => setClientMatches({ query: nameQuery, results, error: null }))
                .catch((err) => {
                    if (err.name !== 'AbortError') setClientMatches({ query: nameQuery, results: [], error: err.message })
                })
        }, 250)

        return () => {
            clearTimeout(timer)
            controller.abort()
        }
    }, [shopId, nameQuery, fields.clientId])

    const showMatches = nameQuery && !fields.clientId && !matchesDismissed &&
        (clientMatches.results.length > 0 || clientMatches.error)

    //Typing in either name field means it's no longer the client that was picked
    function handleNameChange(key, value) {
        setFields({...fields, [key]: value, clientId: null})
        setMatchesDismissed(false)
    }

    function handlePickClient(client) {
        setFields({
            ...fields,
            clientId: client.client_id,
            clientFirstName: client.first_name ?? '',
            clientLastName: client.last_name ?? '',
            clientPhone: client.phone ?? '',
            clientEmail: client.email ?? '',
        })
    }

    function handleClearClient() {
        setFields({...fields, clientId: null, clientFirstName: '', clientLastName: '', clientPhone: '', clientEmail: ''})
        setMatchesDismissed(false)
    }

    function handleAllSalons() {
        navigate(`/home`)
    }

    function handleBack() {
        navigate(-1)
    }

    return(
        <div className="new-appointment">
            <NavMenu onBack={handleAllSalons} shops={shopsOwned} currShop={shopId} onShopChange={(shopId) => navigate(`/dashboard/${shopId}`)} />
            <div className="new-appointment__content">
                <div className="new-appointment__header">
                    <button type="button" className="new-appointment__back" onClick={handleBack}>
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                            strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                            <path d="M15 6l-6 6 6 6" />
                        </svg>
                        Back to Today
                    </button>
                    <h1>New appointment</h1>
                    <p>Book a client at this salon.</p>
                </div>

                <form className="new-appointment__form">
                    <section className="new-appointment__section" aria-labelledby="na-client">
                        <h2 id="na-client" className="new-appointment__heading">Client</h2>
                        <div className="new-appointment__pair">
                            <label className="new-appointment__field">
                                First name
                                <input type="text" value = {fields.clientFirstName} onChange={(e) => handleNameChange('clientFirstName', e.target.value)} name="first_name" autoComplete="given-name" placeholder="First name" required />
                            </label>
                            <label className="new-appointment__field">
                                Last name
                                <input type="text" value = {fields.clientLastName} onChange={(e) => handleNameChange('clientLastName', e.target.value)} name="last_name" autoComplete="family-name" placeholder="Last name" required />
                            </label>
                        </div>

                        {showMatches && (
                            <div className="new-appointment__matches" aria-live="polite">
                                <div className="new-appointment__matches-header">
                                    <span>Existing clients</span>
                                    <button type="button" className="new-appointment__matches-dismiss" onClick={() => setMatchesDismissed(true)}>
                                        New client
                                    </button>
                                </div>
                                {clientMatches.error ? (
                                    <p className="new-appointment__matches-error">Couldn't search clients: {clientMatches.error}</p>
                                ) : (
                                    <ul className="new-appointment__matches-list">
                                        {clientMatches.results.map((client) => (
                                            <li key={client.client_id}>
                                                <button type="button" className="new-appointment__match" onClick={() => handlePickClient(client)}>
                                                    <strong>{client.first_name} {client.last_name}</strong>
                                                    <span>{[client.phone, client.email].filter(Boolean).join(' · ')}</span>
                                                </button>
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            </div>
                        )}

                        {fields.clientId && (
                            <p className="new-appointment__picked" role="status">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                    strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                    <path d="M5 12.5l4.5 4.5L19 7.5" />
                                </svg>
                                Booking for an existing client
                                <button type="button" className="new-appointment__picked-clear" onClick={handleClearClient}>
                                    Clear
                                </button>
                            </p>
                        )}
                        <div className="new-appointment__pair">
                            <label className="new-appointment__field">
                                Phone
                                <input type="tel" value = {fields.clientPhone} onChange={(e) => setFields({...fields, clientPhone: e.target.value})} name="phone" autoComplete="tel" placeholder="(555) 000-0000" required />
                            </label>
                            <label className="new-appointment__field">
                                <span>Email <span className="new-appointment__optional">(optional)</span></span>
                                <input type="email" value = {fields.clientEmail} onChange={(e) => setFields({...fields, clientEmail: e.target.value})} name="email" autoComplete="email" placeholder="name@example.com" />
                            </label>
                        </div>
                    </section>

                    <section className="new-appointment__section" aria-labelledby="na-when">
                        <h2 id="na-when" className="new-appointment__heading">When</h2>
                        <div className="new-appointment__pair">
                            <label className="new-appointment__field">
                                Date
                                <DatePicker
                                    selected={fields.date}
                                    onChange={(date) => setFields({...fields, date: date})}
                                    name="date"
                                    dateFormat="EEEE, MMMM d"
                                    placeholderText="Pick a date"
                                    minDate={new Date()}
                                    calendarClassName="new-appointment__calendar"
                                    wrapperClassName="new-appointment__date"
                                    autoComplete="off"
                                    required
                                />
                            </label>
                            <label className="new-appointment__field">
                                Time
                                <DatePicker
                                    selected={fields.time}
                                    onChange={(time) => setFields({...fields, time: time})}
                                    name="time"
                                    showTimeSelect
                                    showTimeSelectOnly
                                    timeIntervals={15}
                                    timeCaption="Time"
                                    dateFormat="h:mm aa"
                                    placeholderText="Pick a time"
                                    calendarClassName="new-appointment__calendar"
                                    wrapperClassName="new-appointment__date"
                                    autoComplete="off"
                                    required
                                />
                            </label>
                        </div>
                    </section>

                    <section className="new-appointment__section" aria-labelledby="na-services">
                        <div className="new-appointment__heading-row">
                            <h2 id="na-services" className="new-appointment__heading">Services and techs</h2>
                            <span className="new-appointment__count">{serviceCount}</span>
                        </div>

                        <div className="new-appointment__add">
                            <label className="new-appointment__field">
                                Add a service
                                <select name="service" value={pickedServiceId} onChange={(e) => setPickedServiceId(e.target.value)}>
                                    <option value="">Choose a service</option>
                                    {shopServices.map((service) => (
                                        <option key={service.service_id} value={service.service_id}>
                                            {service.name}{service.duration ? ` · ${formatDuration(service.duration)}` : ''}
                                        </option>
                                    ))}
                                </select>
                            </label>
                            <button type="button" className="new-appointment__button new-appointment__button--dark" onClick={handleAddService} disabled={!pickedServiceId}>
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                    strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                                    <path d="M12 5v14M5 12h14" />
                                </svg>
                                Add
                            </button>
                        </div>

                        {servicesError && (
                            <p className="new-appointment__matches-error" role="alert">Couldn't load this salon's services: {servicesError}</p>
                        )}

                        <ul className="new-appointment__services">
                            {fields.services.map((service) => (
                                <li key={service.key} className="new-appointment__service">
                                    <span className="new-appointment__service-info">
                                        <strong>{service.name}</strong>
                                        {service.duration && <span>{formatDuration(service.duration)}</span>}
                                    </span>
                                    <label className="new-appointment__field new-appointment__field--small">
                                        Tech
                                        <select name="tech" defaultValue="">
                                            <option value="">Next available (queue)</option>
                                        </select>
                                    </label>
                                    <button type="button" className="new-appointment__remove" aria-label={`Remove ${service.name}`}
                                        onClick={() => handleRemoveService(service.key)}>
                                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                                            strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                                            <path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" />
                                        </svg>
                                    </button>
                                </li>
                            ))}
                        </ul>
                        {fields.services.length === 0 && (
                            <p className="new-appointment__empty">No services yet. Add at least one to book the appointment.</p>
                        )}
                        <p className="new-appointment__hint">
                            Only techs with the right skill are listed. Leave a service on Next available and it's assigned from the queue when the client arrives.
                        </p>
                    </section>

                    <section className="new-appointment__section" aria-labelledby="na-notes">
                        <h2 id="na-notes" className="new-appointment__heading">Notes</h2>
                        <label className="new-appointment__field">
                            <span>Notes for the techs <span className="new-appointment__optional">(optional)</span></span>
                            <textarea name="notes" rows="4" placeholder="Shape, length, allergies, group details…" />
                        </label>
                    </section>

                    <div className="new-appointment__footer">
                        <span className="new-appointment__missing"></span>
                        <div className="new-appointment__actions">
                            <button type="button" className="new-appointment__button new-appointment__button--secondary" onClick={handleAllSalons}>
                                Cancel
                            </button>
                            <button type="submit" className="new-appointment__button new-appointment__button--primary" onClick={handleSubmit}>
                                Create appointment
                            </button>
                        </div>
                    </div>
                </form>
            </div>
        </div>
    )
}
export default NewAppointment;
