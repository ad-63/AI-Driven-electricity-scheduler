# ======================================================================
# STEP 1: THE APPLIANCE CLASS  (represents one "variable" in the CSP)
# ======================================================================

class Appliance:
    """
    Represents a single household appliance and its scheduling rules.

    Attributes:
        name            : appliance's name, e.g. "AC"
        power_kw        : how much power it draws, in kilowatts (kW)
        duration_hours  : how many hours it must run for, once started
        window_start    : earliest hour (0-23) it is allowed to start
        window_end      : latest hour it must be FINISHED by (exclusive)
    """

    def __init__(self, name, power_kw, duration_hours, window_start, window_end):
        self.name = name
        self.power_kw = power_kw
        self.duration_hours = duration_hours
        self.window_start = window_start
        self.window_end = window_end

    def possible_start_times(self):
        """
        Returns every hour this appliance COULD start at, such that it
        still finishes before its comfort window closes.
        This is the appliance's "domain" in CSP terms.
        """
        latest_possible_start = self.window_end - self.duration_hours
        return list(range(self.window_start, latest_possible_start + 1))

    def occupied_hours(self, start_time):
        """Given a start time, returns every hour the appliance would be running."""
        return list(range(start_time, start_time + self.duration_hours))


# ======================================================================
# STEP 2: THE SCHEDULER  (this is where the Backtracking Search lives)
# ======================================================================

class HouseholdScheduler:
    """
    Solves the appliance-scheduling problem using Backtracking Search.

    Given a list of appliances, a price for every hour of the day, and
    the house's maximum safe power capacity, this class searches for
    the schedule that satisfies ALL constraints and costs the LEAST.
    """

    def __init__(self, appliances, hourly_prices, max_capacity_kw):
        self.appliances = appliances
        self.hourly_prices = hourly_prices        # list of 24 prices (one per hour)
        self.max_capacity_kw = max_capacity_kw

        self.best_schedule = None                 # will hold {Appliance: start_time}
        self.best_cost = float("inf")              # start with "infinitely expensive"

    # ------------------------------------------------------------------
    # Works out the electricity cost of running ONE appliance at ONE
    # particular start time, using the hourly price list.
    # ------------------------------------------------------------------
    def _cost_of(self, appliance, start_time):
        hours = appliance.occupied_hours(start_time)
        return sum(self.hourly_prices[h] * appliance.power_kw for h in hours)

    # ------------------------------------------------------------------
    # This is the CONSTRAINT CHECK. It answers:
    # "If I schedule this appliance at this start time, does the total
    #  power used in any hour go over the house's safe capacity?"
    # ------------------------------------------------------------------
    def _is_consistent(self, appliance, start_time, current_schedule):
        for hour in appliance.occupied_hours(start_time):
            total_load_this_hour = appliance.power_kw

            # Add up the power of every appliance already scheduled
            # that would ALSO be running during this same hour.
            for other_appliance, other_start in current_schedule.items():
                if hour in other_appliance.occupied_hours(other_start):
                    total_load_this_hour += other_appliance.power_kw

            if total_load_this_hour > self.max_capacity_kw:
                return False  # this slot would overload the house

        return True  # safe to use this slot

    # ------------------------------------------------------------------
    # Public method: kicks off the search and returns the best result.
    # ------------------------------------------------------------------
    def solve(self):
        self._backtrack(current_schedule={}, remaining_appliances=list(self.appliances))
        return self.best_schedule, self.best_cost

    # ------------------------------------------------------------------
    # THE BACKTRACKING SEARCH ITSELF.
    # This function calls itself (recursion) — one call per appliance.
    # ------------------------------------------------------------------
    def _backtrack(self, current_schedule, remaining_appliances):

        # BASE CASE: every appliance has been given a start time.
        # Check the total cost of this complete schedule, and keep it
        # only if it beats the best one found so far.
        if not remaining_appliances:
            total_cost = sum(
                self._cost_of(appliance, start_time)
                for appliance, start_time in current_schedule.items()
            )
            if total_cost < self.best_cost:
                self.best_cost = total_cost
                self.best_schedule = dict(current_schedule)
            return

        # Take the next appliance that still needs a start time.
        appliance = remaining_appliances[0]
        remaining_after_this_one = remaining_appliances[1:]

        # Try its possible start times, CHEAPEST HOUR FIRST.
        # This is what makes the search "prioritize" low-cost hours,
        # as required — cheap options get explored before expensive ones.
        candidate_times = appliance.possible_start_times()
        candidate_times.sort(key=lambda t: self._cost_of(appliance, t))

        for start_time in candidate_times:
            if self._is_consistent(appliance, start_time, current_schedule):
                current_schedule[appliance] = start_time      # ASSIGN
                self._backtrack(current_schedule, remaining_after_this_one)  # RECURSE
                del current_schedule[appliance]                # UNDO (this is the "backtrack" step)


# ======================================================================
# STEP 3: OUTPUT HELPERS  (just for printing nice, readable results)
# ======================================================================

def print_schedule(schedule, hourly_prices, max_capacity_kw):
    """Prints the final schedule, the hourly power usage, and the total cost."""

    print("\n" + "=" * 60)
    print(" FINAL APPLIANCE SCHEDULE")
    print("=" * 60)

    # Sort appliances by their start time, just so the printout reads
    # naturally from morning to night.
    sorted_items = sorted(schedule.items(), key=lambda pair: pair[1])

    for appliance, start_time in sorted_items:
        end_time = start_time + appliance.duration_hours
        print(f"  {appliance.name:<16} -> starts at {start_time:02d}:00, "
              f"ends at {end_time:02d}:00  ({appliance.power_kw} kW)")

    # ------------------------------------------------------------
    # Build the hourly power-usage table, to PROVE the max capacity
    # constraint was never broken.
    # ------------------------------------------------------------
    hourly_usage = [0.0] * 24
    for appliance, start_time in schedule.items():
        for hour in appliance.occupied_hours(start_time):
            hourly_usage[hour] += appliance.power_kw

    print("\n" + "=" * 60)
    print(f" HOURLY POWER USAGE (Max Household Capacity = {max_capacity_kw} kW)")
    print("=" * 60)

    for hour in range(24):
        if hourly_usage[hour] > 0:
            bar = "#" * int(hourly_usage[hour] * 4)   # simple bar chart
            status = "OK" if hourly_usage[hour] <= max_capacity_kw else "OVER LIMIT!"
            print(f"  {hour:02d}:00  {hourly_usage[hour]:>4.1f} kW  {bar:<20} {status}")

    # ------------------------------------------------------------
    # Final total cost of the whole day's schedule.
    # ------------------------------------------------------------
    total_cost = sum(
        hourly_prices[h] * hourly_usage[h] for h in range(24)
    )
    print("\n" + "=" * 60)
    print(f" TOTAL ESTIMATED COST FOR THE DAY: Rs. {total_cost:.2f}")
    print("=" * 60 + "\n")


# ======================================================================
# STEP 4: SAMPLE DATA AND MAIN PROGRAM
# ======================================================================

if __name__ == "__main__":

    # ------------------------------------------------------------
    # Define the 4 sample appliances.
    # Format: name, power_kw, duration_hours, window_start, window_end
    # ------------------------------------------------------------
    appliances = [
        Appliance("AC",               power_kw=1.5, duration_hours=3, window_start=14, window_end=22),
        Appliance("Heater",           power_kw=2.0, duration_hours=2, window_start=5,  window_end=9),
        Appliance("Washing Machine",  power_kw=1.0, duration_hours=1, window_start=0,  window_end=24),
        Appliance("Lights",           power_kw=0.5, duration_hours=5, window_start=17, window_end=23),
    ]

    # ------------------------------------------------------------
    # Define the electricity price for every hour of the day (24 values).
    # This example uses a simple pattern:
    #   - Cheap late at night / early morning
    #   - Expensive during the evening "peak" hours (17:00 - 21:00)
    # ------------------------------------------------------------
    hourly_prices = [
        5, 5, 5, 5, 5, 5,          # 00:00 - 05:00 (cheap, off-peak)
        7, 7, 7, 8, 8, 8,          # 06:00 - 11:00 (normal)
        8, 8, 8, 9, 9, 10,         # 12:00 - 17:00 (normal to rising)
        14, 14, 14, 14, 10, 7,     # 18:00 - 23:00 (evening peak, then cooling off)
    ]

    # ------------------------------------------------------------
    # The house's maximum safe power capacity (like a breaker limit).
    # ------------------------------------------------------------
    max_household_capacity_kw = 5.0

    # ------------------------------------------------------------
    # Run the Backtracking Search to find the best schedule.
    # ------------------------------------------------------------
    scheduler = HouseholdScheduler(appliances, hourly_prices, max_household_capacity_kw)
    best_schedule, best_cost = scheduler.solve()

    # ------------------------------------------------------------
    # Print the results in a clean, easy-to-read format.
    # ------------------------------------------------------------
    if best_schedule is None:
        print("No valid schedule could be found with the given constraints.")
    else:
        print_schedule(best_schedule, hourly_prices, max_household_capacity_kw)