#include <iostream>
#include <string>
#include <cmath>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include "route_planner.hpp" // containg djisktra and shortest distance function
#include "driver_profile.hpp" // linking the favorites file
using namespace std;
int findStations(std::istream& stationRequest, std::ostream& stationResults);
class Vehicle
{
private:
    double batteryCapacity; 
    double currentCharge;    // Battery status
    double consumption;      // will tell battery used

public:
    Vehicle(double capacity, double charge, double usage)
    {
        batteryCapacity = capacity;
        currentCharge = charge;
        consumption = usage;
    }

    double remainingRange() const
    {
        double energyLeft = batteryCapacity * currentCharge / 100.0;
        return (energyLeft / consumption) * 100.0;
    }
};

int readRange(istream& input, bool interactive)
{
    double capacity, charge, usage;

    if (!(input >> capacity >> charge >> usage) ||
        !isfinite(capacity) || !isfinite(charge) || !isfinite(usage) ||
        capacity <= 0 || charge < 0 || charge > 100 || usage <= 0)
    {
        cerr << "Invalid battery values.\n";
        return 1;
    }

    Vehicle car(capacity, charge, usage);

    if (interactive)
        cout << "Estimated remaining range: ";

    cout << car.remainingRange() << (interactive ? " km\n" : "\n");
    return 0;
}

bool saveConsoleEntry(char type, const string& value)
{
    ofstream file("console_profile.log", ios::app);

    if (!(file << type << '|' << value << endl))
    {
        cerr << "Could not save to console_profile.log.\n";
        return false;
    }

    return true;
}

void viewConsoleEntries(char type)
{
    ifstream file("console_profile.log");
    ostringstream snapshot;

    // Reuse the same favorites list and history queue as the website.
    if (file && greenroad_profile::run(file, snapshot) != 0)
        return;

    istringstream saved(snapshot.str());
    string line;
    bool found = false;

    while (getline(saved, line))
    {
        if (line.size() > 2 && line[0] == type)
        {
            cout << "  " << line.substr(2) << '\n';
            found = true;
        }
    }

    if (!found)
    {
        if (type == 'F')
            cout << "No favorite stations yet.\n";
        else
            cout << "No recent searches or routes yet.\n";
    }
}

void searchFromMenu()
{
    string query, filters;

    cout << "Station ID or city (Enter for all): ";
    if (!getline(cin, query))
        return;

    cout << "Connector status min_kW max_price (Enter for All All 0 -1): ";
    if (!getline(cin, filters))
        return;

    if (filters.empty())
        filters = "All All 0 -1";

    istringstream request(query + "\n" + filters + "\n");
    ostringstream results;

    if (findStations(request, results) != 0)
        return;

    string searchName = query.empty() ? "All stations" : query;
    saveConsoleEntry('H', "Station search: " + searchName + " | " + filters);

    string rows = results.str();

    if (rows.empty())
    {
        cout << "No matching stations.\n";
        return;
    }

    cout << "ID\tCity\tConnector\tStatus\tkW\tPKR/kWh\n" << rows;
    cout << "Enter a displayed station ID to save it, or press Enter to skip: ";

    string selected;
    if (!getline(cin, selected) || selected.empty())
        return;

    istringstream table(rows);
    string row;

    while (getline(table, row))
    {
        string stationID = row.substr(0, row.find('\t'));

        if (stationID == selected)
        {
            if (saveConsoleEntry('F', selected))
                cout << "Station is in your favorites.\n";

            return;
        }
    }

    cout << "Use a station ID exactly as shown in the results.\n";
}

int runConsoleMenu()
{
    string choice, line;

    while (true)
    {
        cout << "\n--- GreenRoad.pk ---\n"
             << "1. Search stations and save a favorite\n"
             << "2. Plan a route\n"
             << "3. Calculate battery range\n"
             << "4. View favorite stations\n"
             << "5. View recent searches and routes\n"
             << "0. Exit\n"
             << "Choice: ";

        if (!getline(cin, choice) || choice == "0")
            return 0;

        if (choice == "1")
        {
            searchFromMenu();
        }
        else if (choice == "2")
        {
            cout << "Enter origin destination connector capacity charge% "
                 << "consumption distance|cost starting_tariff\n"
                 << "Example: Islamabad Lahore CCS2 40 100 20 distance 50\n> ";

            if (!getline(cin, line))
                return 0;

            istringstream request(line);
            ostringstream result;

            if (greenroad_route::run(request, result, cerr, false) == 0)
            {
                string trip = result.str();
                cout << trip;

                string summary = trip.substr(0, trip.find('\n'));
                saveConsoleEntry('H', "Route: " + line + " | " + summary);
            }
        }
        else if (choice == "3")
        {
            cout << "Enter capacity (kWh), charge (%) and consumption "
                 << "(kWh/100 km), separated by spaces: ";

            if (!getline(cin, line))
                return 0;

            istringstream values(line);
            readRange(values, true);
        }
        else if (choice == "4")
        {
            viewConsoleEntries('F');
        }
        else if (choice == "5")
        {
            viewConsoleEntries('H');
        }
        else
        {
            cout << "Choose a number from 0 to 5.\n";
        }
    }
}

int main(int argc, char* argv[])
{
    if (argc == 1)
        return runConsoleMenu();

    if (argc == 2)
    {
        string command = argv[1];

        if (command == "range")
            return readRange(cin, false);

        if (command == "stations")
            return findStations(cin, cout);

        if (command == "profile")
            return greenroad_profile::run(cin, cout);

        if (command == "route" || command == "route-web")
            return greenroad_route::run(cin, cout, cerr, command == "route-web");
    }

    cerr << "Usage: ev_engine [range|stations|route|route-web|profile]\n";
    return 1;
}