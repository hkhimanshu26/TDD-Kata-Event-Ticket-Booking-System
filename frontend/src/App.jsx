import { useEffect, useState } from 'react'

const API = 'http://127.0.0.1:8000'

const categories = ['All', 'Technology', 'Music', 'Business', 'Sports', 'Education']

function App() {
  const [events, setEvents] = useState([])
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [token, setToken] = useState(localStorage.getItem('token') || '')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showLogin, setShowLogin] = useState(false)
  const [isRegister, setIsRegister] = useState(false)
  const [selected, setSelected] = useState(null)
  const [ticketCount, setTicketCount] = useState(1)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [myBookings, setMyBookings] = useState([])
  const [page, setPage] = useState('events')

  async function loadEvents() {
    try {
      const params = new URLSearchParams()
      if (search) params.set('search', search)
      if (category !== 'All') params.set('category', category)
      const response = await fetch(`${API}/api/events?${params}`)
      if (!response.ok) throw new Error('Could not load events')
      const data = await response.json()
      setEvents(Array.isArray(data) ? data : data.events || [])
    } catch (error) {
      setMessage(`${error.message}. Make sure the backend is running.`)
    }
  }

  useEffect(() => {
    const timer = setTimeout(loadEvents, 300)
    return () => clearTimeout(timer)
  }, [search, category])

  
async function login(event) {
  event.preventDefault()
  setLoading(true)
  setMessage('')
  try {
    const endpoint = isRegister ? 'register' : 'login'
    const response = await fetch(`${API}/api/auth/${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    })
    const data = await response.json()
    if (!response.ok) throw new Error(data.detail || 'Request failed')

    if (isRegister) {
      setMessage('Registration successful! Please sign in.')
      setIsRegister(false)
    } else {
      setToken(data.access_token)
      localStorage.setItem('token', data.access_token)
      setShowLogin(false)
      setMessage('Login successful!')
    }
  } catch (error) {
    setMessage(error.message)
  } finally {
    setLoading(false)
  }
}


  async function book(event) {
    if (!token) {
      setShowLogin(true)
      setMessage('Please log in before booking.')
      return
    }
    setLoading(true)
    setMessage('')
    try {
      const response = await fetch(`${API}/api/bookings`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ event_id: event.id, ticket_count: Number(ticketCount) }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Booking failed')
      setMessage('Your tickets have been booked successfully!')
      setSelected(null)
      loadEvents()
    } catch (error) {
      setMessage(error.message)
    } finally {
      setLoading(false)
    }
  }

  async function loadBookings() {
    if (!token) {
      setShowLogin(true)
      return
    }
    try {
      const response = await fetch(`${API}/api/bookings`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not load bookings')
      setMyBookings(Array.isArray(data) ? data : data.bookings || [])
      setPage('bookings')
    } catch (error) {
      setMessage(error.message)
    }
  }

  async function cancelBooking(id) {
    if (!window.confirm('Cancel this booking?')) return
    try {
      const response = await fetch(`${API}/api/bookings/${id}/cancel`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Cancellation failed')
      setMessage('Booking cancelled successfully.')
      loadBookings()
      loadEvents()
    } catch (error) {
      setMessage(error.message)
    }
  }

  function logout() {
    localStorage.removeItem('token')
    setToken('')
    setPage('events')
    setMessage('You have been logged out.')
  }

  const money = value => `\u20B9${Number(value || 0).toLocaleString('en-IN')}`

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-4">
          <button onClick={() => setPage('events')} className="text-left">
            <span className="text-2xl font-black tracking-tight text-indigo-700">Event<span className="text-slate-900">Sphere.</span></span>
            <span className="block text-xs text-slate-500">Discover. Book. Experience.</span>
          </button>
          <nav className="flex items-center gap-2 text-sm font-semibold">
            <button onClick={() => setPage('events')} className="rounded-xl px-3 py-2 hover:bg-slate-100">Explore</button>
            <button onClick={loadBookings} className="rounded-xl px-3 py-2 hover:bg-slate-100">My Bookings</button>
            {token
              ? <button onClick={logout} className="rounded-xl bg-slate-900 px-4 py-2 text-white">Logout</button>
              : <button onClick={() => setShowLogin(true)} className="rounded-xl bg-indigo-600 px-4 py-2 text-white">Login</button>}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-8">
        {page === 'events' ? (
          <>
            <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-700 via-violet-700 to-slate-900 px-7 py-12 text-white md:px-12 md:py-16">
              <p className="mb-3 text-sm font-bold uppercase tracking-[0.2em] text-indigo-200">Your next experience starts here</p>
              <h1 className="max-w-2xl text-4xl font-black leading-tight md:text-6xl">Find events worth remembering.</h1>
              <p className="mt-4 max-w-xl text-indigo-100">Discover experiences, connect with people, and book your next unforgettable event.</p>
              <div className="mt-8 flex max-w-2xl flex-col gap-3 sm:flex-row">
                <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search events, venues..." className="min-w-0 flex-1 rounded-xl border border-white/30 bg-white px-4 py-3 text-slate-900 outline-none focus:ring-2 focus:ring-indigo-300" />
                <button onClick={loadEvents} className="rounded-xl bg-amber-400 px-6 py-3 font-bold text-slate-950 hover:bg-amber-300">Find Events</button>
              </div>
            </section>

            <section className="py-9">
              <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
                <div>
                  <p className="text-sm font-bold uppercase tracking-widest text-indigo-600">What's happening</p>
                  <h2 className="mt-1 text-3xl font-extrabold">Explore Events</h2>
                </div>
                <span className="text-sm text-slate-500">{events.length} events found</span>
              </div>
              <div className="mb-7 flex flex-wrap gap-2">
                {categories.map(item => (
                  <button key={item} onClick={() => setCategory(item)} className={`rounded-full px-4 py-2 text-sm font-semibold transition ${category === item ? 'bg-indigo-600 text-white' : 'border border-slate-200 bg-white text-slate-600 hover:border-indigo-400'}`}>{item}</button>
                ))}
              </div>

              {events.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-5 py-16 text-center">
                  <div className="text-4xl">No events yet</div>
                  <h3 className="mt-3 text-xl font-bold">No events found</h3>
                  <p className="mt-2 text-slate-500">Try another search or category, or add events using your admin account.</p>
                </div>
              ) : (
                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                  {events.map(event => (
                    <article key={event.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                      <div className="flex h-36 items-center justify-center bg-gradient-to-br from-indigo-100 to-violet-200 text-6xl">EVENT</div>
                      <div className="p-5">
                        <span className="rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-700">{event.category || 'Event'}</span>
                        <h3 className="mt-3 text-xl font-extrabold">{event.name || event.title}</h3>
                        <p className="mt-2 text-sm text-slate-500">Location: {event.venue || 'Venue to be announced'}</p>
                        <p className="mt-1 text-sm text-slate-500">Date: {event.starts_at ? new Date(event.starts_at).toLocaleString() : 'Date to be announced'}</p>
                        <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                          <div><p className="text-xs text-slate-500">Ticket price</p><p className="text-xl font-black text-indigo-700">{money(event.ticket_price ?? event.price)}</p></div>
                          <button onClick={() => { setSelected(event); setTicketCount(1) }} className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-bold text-white hover:bg-indigo-700">Book Now</button>
                        </div>
                        <p className="mt-3 text-xs text-slate-400">{event.available_seats ?? event.seats_available ?? 'Not specified'} seats available</p>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          </>
        ) : (
          <section className="py-8">
            <h1 className="text-3xl font-black">My Bookings</h1>
            <p className="mt-2 text-slate-500">Your ticket reservations in one place.</p>
            <div className="mt-6 grid gap-4">
              {myBookings.length === 0 ? <p className="rounded-xl bg-white p-8 text-center text-slate-500">You don't have any bookings yet.</p> : myBookings.map(booking => (
                <div key={booking.id} className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border bg-white p-5">
                  <div><h3 className="font-bold">Booking #{booking.id}</h3><p className="mt-1 text-sm text-slate-500">{booking.ticket_count} tickets Â· {money(booking.total_price)}</p><p className="text-xs text-slate-400">Status: {booking.status}</p></div>
                  {String(booking.status).toLowerCase() !== 'cancelled' && <button onClick={() => cancelBooking(booking.id)} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 hover:bg-red-50">Cancel booking</button>}
                </div>
              ))}
            </div>
          </section>
        )}

        {message && <div className="fixed bottom-5 right-5 z-30 max-w-sm rounded-xl border border-slate-200 bg-white px-5 py-4 text-sm font-semibold shadow-xl">{message}<button onClick={() => setMessage('')} className="ml-3 text-indigo-600">Dismiss</button></div>}
      </main>

      {showLogin && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/60 p-4">
          <form onSubmit={login} className="w-full max-w-md rounded-3xl bg-white p-7 shadow-2xl">
            <div className="flex items-center justify-between"><h2 className="text-2xl font-black">
  {isRegister ? 'Create account' : 'Welcome back'}
</h2><button type="button" onClick={() => setShowLogin(false)} className="text-2xl text-slate-400">Ã—</button></div>
            <p className="mt-2 text-sm text-slate-500">Sign in to book and manage your tickets.</p>
            <label className="mt-6 block text-sm font-bold">Email</label>
            <input required type="email" value={email} onChange={e => setEmail(e.target.value)} className="mt-2 w-full rounded-xl border p-3 outline-none focus:border-indigo-500" placeholder="you@example.com" />
            <label className="mt-4 block text-sm font-bold">Password</label>
            <input required type="password" value={password} onChange={e => setPassword(e.target.value)} className="mt-2 w-full rounded-xl border p-3 outline-none focus:border-indigo-500" placeholder="Your password" />
            <button disabled={loading} className="mt-6 w-full rounded-xl bg-indigo-600 py-3 font-bold text-white disabled:opacity-50">{loading ? 'Please wait...' : isRegister ? 'Create Account' : 'Sign In'}</button>
            <button
  type="button"
  onClick={() => setIsRegister(!isRegister)}
  className="mt-4 w-full text-sm font-semibold text-indigo-600"
>
  {isRegister
    ? 'Already registered? Sign in'
    : 'New here? Create an account'}
</button>
          </form>
        </div>
      )}

      {selected && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/60 p-4">
          <div className="w-full max-w-md rounded-3xl bg-white p-7 shadow-2xl">
            <div className="flex items-center justify-between"><h2 className="text-2xl font-black">Book tickets</h2><button onClick={() => setSelected(null)} className="text-2xl text-slate-400">Ã—</button></div>
            <h3 className="mt-4 text-lg font-bold">{selected.name || selected.title}</h3>
            <p className="mt-1 text-sm text-slate-500">{selected.venue}</p>
            <label className="mt-6 block text-sm font-bold">Number of tickets</label>
            <input type="number" min="1" max={selected.available_seats ?? 99} value={ticketCount} onChange={e => setTicketCount(e.target.value)} className="mt-2 w-full rounded-xl border p-3" />
            <div className="mt-5 flex justify-between border-t pt-4"><span className="font-semibold text-slate-500">Estimated total</span><strong className="text-xl text-indigo-700">{money((selected.ticket_price ?? selected.price) * ticketCount)}</strong></div>
            <button disabled={loading || Number(ticketCount) < 1} onClick={() => book(selected)} className="mt-5 w-full rounded-xl bg-indigo-600 py-3 font-bold text-white disabled:opacity-50">{loading ? 'Processing...' : 'Confirm Booking'}</button>
          </div>
        </div>
      )}

      <footer className="border-t bg-white py-6 text-center text-sm text-slate-500">Â© {new Date().getFullYear()} EventSphere. Built for unforgettable experiences.</footer>
    </div>
  )
}

export default App
