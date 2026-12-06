#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <cctype>
using namespace std;
//this function uses linear search. Time complexity O(n).
struct ChargingStation
{
    string id, city, connector, status;
    double powerKW, price;
};

// function for matching 
string searchText(string text)
{
    for (char& ch : text)
    {
        if (ch == '_')
            ch = ' ';
        else
            ch = static_cast<char>(tolower(static_cast<unsigned char>(ch)));
    }
    return text;
}

int findStations(std::istream& stationRequest, std::ostream& stationResults)
{
    string query, connector, status;
    double minPower, maxPrice;

    // First line contains the station ID or city, which may contain spaces.
    getline(stationRequest, query);

    // Second line contains the four filters.
    if (!(stationRequest >> connector >> status >> minPower >> maxPrice))
    {
        stationResults << "Could not read the station filters.";
        return 1;
    }

    ifstream file("stations.txt");
    if (!file)
    {
        cerr << "Could not open stations.txt in the project folder.";
        return 1;
    }

    query = searchText(query);
    string line;
    int lineNumber = 0;

    while (getline(file, line))
    {
        ++lineNumber;
        istringstream row(line);
        ChargingStation s;

        if (!(row >> s.id))
            continue;  // Skip blank lines.

        string extra;
        if (!(row >> s.city >> s.connector >> s.status >> s.powerKW >> s.price)
            || (row >> extra))
        {
            cerr << "Check the six fields on line " << lineNumber << " of stations.txt.";
            return 1;
        }

        bool matchesText = searchText(s.id).find(query) != string::npos ||
                           searchText(s.city).find(query) != string::npos;

        if (matchesText &&
            (connector == "All" || connector == s.connector) &&
            (status == "All" || status == s.status) &&
            s.powerKW >= minPower &&
            (maxPrice < 0 || s.price <= maxPrice))
        {
            cout << s.id << '\t' << s.city << '\t' << s.connector << '\t'
                 << s.status << '\t' << s.powerKW << '\t' << s.price << '\n';
        }
    }

    if (file.bad())
    {
        cerr << "Error reading stations.txt.";
        return 1;
    }

    return 0;
}