// Night mode setting, shared by the map (index.html) and the Rules page (rules.html).
// Auto goes dark from sunset to sunrise. Tapping the Night button in auto switches to the other look and
// keeps it; tapping again goes back to auto. The choice is saved on the phone as 'nightMode'.
const Night = (function () {
  let mode = 'auto';   // 'auto', 'on' or 'off'
  try { mode = localStorage.getItem('nightMode') || 'auto'; } catch (err) {}
  if (!['auto', 'on', 'off'].includes(mode)) mode = 'auto';
  let place = null;    // [lat, lon] once the driver turns on their location; never saved or sent

  // Without a location: the middle of the phone's time zone, which is close enough for sunset
  function guessPlace() {
    const year = new Date().getFullYear();
    const standard = Math.max(new Date(year, 0, 1).getTimezoneOffset(), new Date(year, 6, 1).getTimezoneOffset());
    const lat = { 240: 18, 540: 62, 600: 21 }[standard] || 39.5;   // Puerto Rico, Alaska, Hawaii, or the lower 48
    return [lat, -standard / 4];
  }

  // Is the sun below the horizon? Short version of the NOAA formula, good to a few minutes.
  function sunIsDown(when, at) {
    const rad = Math.PI / 180;
    const days = when / 86400000 - 10957.5;   // since noon UTC, Jan 1, 2000
    const mean = (357.529 + 0.98560028 * days) * rad;
    const sun = (280.459 + 0.98564736 * days + 1.915 * Math.sin(mean) + 0.02 * Math.sin(2 * mean)) * rad;
    const tilt = (23.439 - 0.00000036 * days) * rad;
    const height = Math.asin(Math.sin(tilt) * Math.sin(sun));
    const across = Math.atan2(Math.cos(tilt) * Math.sin(sun), Math.cos(sun));
    const hour = (280.46062 + 360.98564737 * days + at[1]) * rad - across;
    return Math.asin(Math.sin(at[0] * rad) * Math.sin(height) +
      Math.cos(at[0] * rad) * Math.cos(height) * Math.cos(hour)) / rad < -0.83;
  }

  return {
    get mode() { return mode; },
    set place(at) { place = at; },
    sunIsDown: sunIsDown,
    isOn() { return mode === 'auto' ? sunIsDown(Date.now(), place || guessPlace()) : mode === 'on'; },
    tap() {
      mode = mode === 'auto' ? (this.isOn() ? 'off' : 'on') : 'auto';
      try { localStorage.setItem('nightMode', mode); } catch (err) {}
    }
  };
})();
