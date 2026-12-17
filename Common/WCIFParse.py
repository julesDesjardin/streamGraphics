from random import seed

from Common import utils


def getVenueName(wcif, venueId):
    for venue in wcif['schedule']['venues']:
        if venue['id'] == venueId:
            return venue['name']
    return 'VENUE NOT FOUND'


def getRoomName(wcif, venueId, roomId):
    for venue in wcif['schedule']['venues']:
        if venue['id'] == venueId:
            for room in venue['rooms']:
                if room['id'] == roomId:
                    return room['name']
    return 'ROOM NOT FOUND'


def getVenueId(wcif, venueName):
    for venue in wcif['schedule']['venues']:
        if venue['name'] == venueName:
            return venue['id']
    return 'VENUE NOT FOUND'


def getRoomId(wcif, venueId, roomName):
    for venue in wcif['schedule']['venues']:
        if venue['id'] == venueId:
            for room in venue['rooms']:
                if room['name'] == roomName:
                    return room['id']
    return 'ROOM NOT FOUND'


def getRoomColor(wcif, venueId, roomId):
    for venue in wcif['schedule']['venues']:
        if venue['id'] == venueId:
            for room in venue['rooms']:
                if room['id'] == roomId:
                    return room['color']
    return 'ROOM NOT FOUND'


def getVenues(wcif):
    result = []
    for venue in wcif['schedule']['venues']:
        result.append(venue['name'])
    return result


def getRooms(wcif, venueId):
    result = []
    for venue in wcif['schedule']['venues']:
        if venue['id'] == venueId:
            for room in venue['rooms']:
                result.append(room['name'])
    return result


def getActivities(wcif, venueId, roomId):
    activities = {}
    for venue in wcif['schedule']['venues']:
        if venueId == -1 or venue['id'] == venueId:
            for room in venue['rooms']:
                if roomId == -1 or room['id'] == roomId:
                    for activity in room['activities']:
                        for childActivity in activity['childActivities']:
                            activities[childActivity['id']] = childActivity["activityCode"]
    return activities


def getActivityIds(wcif, venueId, roomId, event, round, group):
    activities = getActivities(wcif, venueId, roomId)
    result = []
    for activity in activities:
        if activities[activity] == f'{utils.EVENTS[event]}-r{round}-g{group}':
            result.append(activity)
    return result


def getPb(wcif, competitor, event, singleOrAverage):
    for pb in wcif['persons'][competitor]['personalBests']:
        if pb['eventId'] == utils.EVENTS[event] and pb['type'] == singleOrAverage:
            return pb['best']
    return utils.DNF_RESULT


def getRanking(wcif, competitor, event, singleOrAverage, scale):
    for pb in wcif['persons'][competitor]['personalBests']:
        if pb['eventId'] == utils.EVENTS[event] and pb['type'] == singleOrAverage:
            return pb[f'{scale}Ranking']
    return utils.MAX_RANKING


def getRoundResult(wcif, competitor, event, round, singleOrAverage):
    if round is None:
        return utils.DNF_RESULT
    registrantId = wcif['persons'][competitor]['registrantId']
    for wcifEvent in wcif['events']:
        if (wcifEvent['id'] == utils.EVENTS[event]):
            for wcifRound in wcifEvent['rounds']:
                if (wcifRound['id'] == f'{utils.EVENTS[event]}-r{round}'):
                    for result in wcifRound['results']:
                        if (result['personId'] == registrantId):
                            if (singleOrAverage == 'single'):
                                return result['best']
                            return result['average']
    return utils.DNF_RESULT


def getRoundRank(wcif, competitor, event, round):
    if round is None:
        return None
    registrantId = wcif['persons'][competitor]['registrantId']
    for wcifEvent in wcif['events']:
        if (wcifEvent['id'] == utils.EVENTS[event]):
            for wcifRound in wcifEvent['rounds']:
                if (wcifRound['id'] == f'{utils.EVENTS[event]}-r{round}'):
                    for result in wcifRound['results']:
                        if (result['personId'] == registrantId):
                            return result['ranking']
    return utils.MAX_RANKING


def getAllCompetitorsRanked(wcif, event):
    competitors = []
    activities = getActivities(wcif, -1, -1)
    eventActivities = []
    for activity in activities:
        activitySplit = activities[activity].split('-')
        if activitySplit[0] == utils.EVENTS[event] and activitySplit[1] == 'r1':  # Only count R1 for seeding
            eventActivities.append(activity)

    for i in range(0, len(wcif['persons'])):
        for assignment in wcif['persons'][i]['assignments']:
            if i not in competitors and assignment['assignmentCode'] == 'competitor' and assignment['activityId'] in eventActivities:
                competitors.append(i)
    competitors.sort(key=lambda x: getRanking(wcif, x, event, utils.SEED_TYPE[utils.EVENTS[event]], 'world'))
    return competitors


def getCompetitors(wcif, venue, room, event, round, group):
    competitors = []
    competitorsRanked = getAllCompetitorsRanked(wcif, event)
    activityIds = getActivityIds(wcif, venue, room, event, round, group)
    for i in range(0, len(wcif['persons'])):
        for assignment in wcif['persons'][i]['assignments']:
            if assignment['assignmentCode'] == 'competitor' and assignment['activityId'] in activityIds:
                seed = competitorsRanked.index(i) + 1 if i in competitorsRanked else utils.MAX_RANKING
                competitors.append((i, seed))
    return competitors


def getRegistrantId(wcif, competitor):
    if competitor == -1:
        return -1
    return wcif['persons'][competitor]['registrantId']


def getCountry(wcif, competitor):
    return wcif['persons'][competitor]['countryIso2']


def getWCAID(wcif, competitor):
    wcaid = wcif['persons'][competitor]['wcaId']
    if wcaid is None:
        return ''
    return wcaid


def getCompetitorName(wcif, competitor):
    return wcif['persons'][competitor]['name']


def getAvatar(wcif, competitor):
    avatar = wcif['persons'][competitor]['avatar']
    if avatar is not None:
        return avatar['url']
    return 'https://assets.worldcubeassociation.org/assets/f1c5695/assets/missing_avatar_thumb-d77f478a307a91a9d4a083ad197012a391d5410f6dd26cb0b0e3118a5de71438.png'


def getColorFromSchedule(wcif, venue, room):
    venueId = getVenueId(wcif, venue)
    roomId = getRoomId(wcif, venueId, room)
    return getRoomColor(wcif, venueId, roomId)


def getTag(wcif, records, competitor, result, event, singleOrAverage):
    if result < 0:
        return ''
    if result > getPb(wcif, competitor, event, singleOrAverage):
        return ''
    # At least PR
    country = utils.COUNTRIES[getCountry(wcif, competitor)][0]
    continent = utils.COUNTRIES[getCountry(wcif, competitor)][1]
    if country in records['national_records'] and \
            utils.EVENTS[event] in records['national_records'][country] and \
            singleOrAverage in records['national_records'][country][utils.EVENTS[event]] and \
            result > records['national_records'][country][utils.EVENTS[event]][singleOrAverage]:
        return 'PR'
    if f'_{continent}' in records['continental_records'] and \
            utils.EVENTS[event] in records['continental_records'][f'_{continent}'] and \
            singleOrAverage in records['continental_records'][f'_{continent}'][utils.EVENTS[event]] and \
            result > records['continental_records'][f'_{continent}'][utils.EVENTS[event]][singleOrAverage]:
        return 'NR'
    if result > records['world_records'][utils.EVENTS[event]][singleOrAverage]:
        return 'CR'
    return 'WR'
