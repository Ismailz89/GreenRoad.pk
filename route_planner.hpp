#ifndef GREENROAD_ROUTE_PLANNER_HPP
#define GREENROAD_ROUTE_PLANNER_HPP

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace greenroad_route
{
using namespace std;
// One road from the current town to a neighboring town.
struct Road
{
    string to;
    string name;
    int km;
};

// A charging station that can be used as a stop.
struct Stop
{
    string id;
    string town;
    double power;
    double price;
};

// Inputs entered by the driver.
struct Trip
{
    string origin;
    string destination;
    string connector;
    string mode;

    double capacity;
    double percent;
    double consumption;
    double startPrice;
};

// A leg runs from the starting point or a charger to the next stop.
struct Leg
{
    int km;
    double cost;
    string track;
    Stop arrival;
};


// 1. MIN-HEAP

template <class Item>
class MinHeap
{
private:
    vector<Item> items;

public:
    bool empty() const
    {
        return items.empty();
    }

    void push(Item item)
    {
        items.push_back(item);
        size_t child = items.size() - 1;

        // Move the new item up until its parent has a smaller priority.
        while (child > 0)
        {
            size_t parent = (child - 1) / 2;

            if (!(items[child] < items[parent]))
                break;

            swap(items[child], items[parent]);
            child = parent;
        }
    }

    Item pop()
    {
        Item smallest = items.front();

        items.front() = items.back();
        items.pop_back();

        size_t parent = 0;

        // Move the replacement down, choosing the smaller child each time.
        while (2 * parent + 1 < items.size())
        {
            size_t child = 2 * parent + 1;
            size_t rightChild = child + 1;

            if (rightChild < items.size() && items[rightChild] < items[child])
                child = rightChild;

            if (!(items[child] < items[parent]))
                break;

            swap(items[parent], items[child]);
            parent = child;
        }

        return smallest;
    }
};


// 2. ROAD GRAPH

struct RoadVisit
{
    int km;
    string previous;
    string road;
};

using Visits = map<string, RoadVisit>;

class RoadGraph
{
private:
    map<string, vector<Road>> neighbors;

public:
    explicit RoadGraph(const string& filename)
    {
        ifstream file(filename);

        if (!file)
            throw runtime_error("Cannot open " + filename);

        string line;

        while (getline(file, line))
        {
            istringstream row(line);
            string from, to, roadName, extra;
            int km;

            if (!(row >> from))
                continue;  // Skip blank lines.

            if (!(row >> to >> roadName >> km) || km <= 0 || (row >> extra))
                throw runtime_error("Invalid road record: " + line);

            // The roads in our dataset allow travel in both directions.
            neighbors[from].push_back({to, roadName, km});
            neighbors[to].push_back({from, roadName, km});
        }

        if (file.bad() || neighbors.empty())
            throw runtime_error("Check " + filename);
    }

    bool contains(const string& town) const
    {
        return neighbors.count(town) != 0;
    }

    // Dijkstra finds every town reachable within one driving leg.
    Visits within(const string& from, double limit) const
    {
        Visits visited;
        MinHeap<pair<int, string>> pending;

        visited[from] = {0, "", ""};
        pending.push({0, from});

        while (!pending.empty())
        {
            auto current = pending.pop();
            int km = current.first;
            const string& town = current.second;

            if (km != visited.at(town).km)
                continue;

            for (const Road& road : neighbors.at(town))
            {
                // Count all roads driven since the last charge.
                if (road.km > limit - km)
                    continue;

                int nextKm = km + road.km;
                auto old = visited.find(road.to);

                if (old != visited.end() && nextKm >= old->second.km)
                    continue;

                visited[road.to] = {nextKm, town, road.name};
                pending.push({nextKm, road.to});
            }
        }

        return visited;
    }

    // Follow the previous towns backward to reconstruct the road names.
    static string track(const Visits& visits, const string& end)
    {
        vector<string> pieces;
        string town = end;

        while (!visits.at(town).previous.empty())
        {
            const RoadVisit& step = visits.at(town);

            pieces.push_back(" --" + step.road + "--> " + town);
            town = step.previous;
        }

        string route = town;

        for (auto it = pieces.rbegin(); it != pieces.rend(); ++it)
            route += *it;

        return route;
    }
};


// 3. ROUTE PLANNER

class RoutePlanner
{
private:
    RoadGraph roads;
    vector<Stop> compatible;

public:
    explicit RoutePlanner(const string& plug) : roads("roads.txt")
    {
        ifstream file("stations.txt");

        if (!file)
            throw runtime_error("Cannot open stations.txt");

        string line;

        while (getline(file, line))
        {
            istringstream row(line);
            Stop station;
            string connector, status, extra;

            if (!(row >> station.id))
                continue;

            if (!(row >> station.town >> connector >> status
                      >> station.power >> station.price)
                || (row >> extra)
                || !roads.contains(station.town)
                || !isfinite(station.power) || station.power <= 0
                || !isfinite(station.price) || station.price < 0)
            {
                throw runtime_error("Invalid station record: " + line);
            }

            if (connector == plug && status == "Available")
                compatible.push_back(station);
        }

        if (file.bad())
            throw runtime_error("Could not read stations.txt");
    }

    bool plan(const Trip& trip, vector<Leg>& legs) const
    {
        legs.clear();

        if (!roads.contains(trip.origin) || !roads.contains(trip.destination))
            throw runtime_error("Use city names from roads.txt (underscores for spaces).");

        if (trip.origin == trip.destination)
            return true;

        // The origin is the first entry. The destination is the last.
        vector<Stop> stops;
        stops.push_back({"", trip.origin, 0, trip.startPrice});

        for (const Stop& station : compatible)
        {
            if (station.town != trip.destination)
                stops.push_back(station);
        }

        stops.push_back({"", trip.destination, 0, 0});

        int goal = static_cast<int>(stops.size()) - 1;

        double fullRange = 100.0 * trip.capacity / trip.consumption;
        double firstRange = trip.capacity * trip.percent / trip.consumption;

        // best[i] stores the smallest distance or cost found for stop i.
        vector<double> best(stops.size(), numeric_limits<double>::infinity());
        vector<int> previous(stops.size(), -1);
        vector<Leg> arrivalLeg(stops.size());

        MinHeap<pair<double, int>> pending;
        best[0] = 0;
        pending.push({0, 0});

        while (!pending.empty())
        {
            auto current = pending.pop();
            int from = current.second;

            if (current.first != best[from])
                continue;

            if (from == goal)
                break;

            // Use the current charge at the origin and full range after charging.
            double range = (from == 0) ? firstRange : fullRange;
            double limit = min(200.0, range);

            Visits reachable = roads.within(stops[from].town, limit);

            for (int to = 1; to <= goal; ++to)
            {
                auto found = reachable.find(stops[to].town);

                if (found == reachable.end() || found->second.km == 0)
                    continue;

                int km = found->second.km;
                double energyUsed = km * (trip.consumption / 100.0);
                double cost = energyUsed * stops[from].price;

                double score = best[from] + (trip.mode == "cost" ? cost : km);

                if (score >= best[to])
                    continue;

                best[to] = score;
                previous[to] = from;

                arrivalLeg[to] = {
                    km,
                    cost,
                    RoadGraph::track(reachable, stops[to].town),
                    stops[to]
                };

                pending.push({score, to});
            }
        }

        if (previous[goal] == -1)
            return false;

        // Work backward from the destination, then put the legs in travel order.
        for (int at = goal; at != 0; at = previous[at])
            legs.push_back(arrivalLeg[at]);

        reverse(legs.begin(), legs.end());
        return true;
    }
};


// 4. ENTRY POINT USED BY main.cpp AND STREAMLIT

inline int run(istream& input, ostream& out, ostream& errors, bool web = false)
{
    try
    {
        Trip trip;

        if (!(input >> trip.origin >> trip.destination >> trip.connector
                    >> trip.capacity >> trip.percent >> trip.consumption
                    >> trip.mode >> trip.startPrice))
        {
            throw runtime_error(
                "Enter origin destination connector capacity percent "
                "consumption distance|cost starting_tariff."
            );
        }

        if (!isfinite(trip.capacity) || trip.capacity <= 0
            || !isfinite(trip.percent) || trip.percent < 0 || trip.percent > 100
            || !isfinite(trip.consumption) || trip.consumption <= 0
            || !isfinite(trip.startPrice) || trip.startPrice < 0
            || (trip.mode != "distance" && trip.mode != "cost"))
        {
            throw runtime_error("Check the EV values, route preference and starting tariff.");
        }

        RoutePlanner planner(trip.connector);
        vector<Leg> legs;

        if (!planner.plan(trip, legs))
        {
            out << (web ? "NONE" : "No qualifying route was found.") << '\n';
            return 0;
        }

        int totalKm = 0;
        double totalCost = 0;

        for (const Leg& leg : legs)
        {
            totalKm += leg.km;
            totalCost += leg.cost;
        }

        out << fixed << setprecision(2);

        if (web)
        {
            out << "OK\t" << totalKm << '\t' << totalCost << '\n';
        }
        else
        {
            out << "Total: " << totalKm
                << " km | Estimated energy cost: PKR " << totalCost << '\n';
        }

        for (const Leg& leg : legs)
        {
            string stop = "Destination";

            if (!leg.arrival.id.empty())
            {
                ostringstream label;
                label << leg.arrival.id << " (" << leg.arrival.power << " kW)";
                stop = label.str();
            }

            if (web)
            {
                out << leg.track << '\t' << leg.km << '\t'
                    << stop << '\t' << leg.cost << '\n';
            }
            else
            {
                out << leg.track << " | " << leg.km << " km | " << stop << '\n';
            }
        }

        return 0;
    }
    catch (const exception& error)
    {
        errors << error.what() << '\n';
        return 1;
    }
}

} // namespace greenroad_route

#endif