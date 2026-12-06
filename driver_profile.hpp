// this function uses the concept of Lists and queue.
// List is used for Favorites.
// Queue is used for history/last searched.

#ifndef GREENROAD_DRIVER_PROFILE_HPP
#define GREENROAD_DRIVER_PROFILE_HPP
#include <algorithm>
#include <iostream>
#include <list>
#include <queue>
#include <string>
namespace greenroad_profile
{
    using namespace std;
    class DriverProfile
    {
    private:
        list<string> favorites;
        queue<string> history;

    public:
        void addFavorite(const string& station)
        {
            if (find(favorites.begin(), favorites.end(), station) == favorites.end())
            {
                favorites.push_back(station);
            }
        }

        void removeFavorite(const string& station)
        {
            favorites.remove(station);
        }

        void addHistory(const string& entry)
        {
            if (history.size() >= 10)
            {
                history.pop();
            }

            history.push(entry);
        }

        void write(ostream& output) const
        {
            for (const string& station : favorites)
            {
                output << "F|" << station << '\n';
            }

            queue<string> recent = history;

            while (!recent.empty())
            {
                output << "H|" << recent.front() << '\n';
                recent.pop();
            }
        }
    };

    inline int run(istream& input, ostream& output)
    {
        DriverProfile profile;
        string line;

        while (getline(input, line))
        {
            if (!line.empty() && line.back() == '\r')
            {
                line.pop_back();
            }

            if (line.empty())
            {
                continue;
            }

            if (line.size() < 3 || line[1] != '|')
            {
                cerr << "Invalid profile entry.\n";
                return 1;
            }

            string value = line.substr(2);

            switch (line[0])
            {
                case 'F': profile.addFavorite(value); break;
                case 'R': profile.removeFavorite(value); break;
                case 'H': profile.addHistory(value); break;
                default:
                    cerr << "Unknown profile action.\n";
                    return 1;
            }
        }

        profile.write(output);
        return 0;
    }
}

#endif