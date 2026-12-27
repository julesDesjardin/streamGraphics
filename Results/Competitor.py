from Common import utils


class Competitor:
    def __init__(self, id, registrationId, name, country, prSingle, prAverage, records, event, preparedFact):
        self.id = id
        self.registrationId = registrationId
        self.name = name
        self.country = country
        self.prSingle = prSingle
        self.recordsAverage = utils.getRecordsAverage(records, country, event, prAverage)
        self.event = event
        self.results = []
        self.bestResult = utils.DNF_RESULT
        self.currentResult = utils.DNF_RESULT
        self.resultFinal = False
        self.resultUpdated = False
        self.factUpdated = False
        self.bpa = None
        self.wpa = None
        self.recordFact = ''
        self.rankingFact = ''
        self.preparedFact = preparedFact

    def toTimeTowerDict(self, rank, event):
        dictCompetitor = {
            'rank': rank,
            'name': self.name,
            'countryFlag': utils.getFlagURL(self.country),
            'solveCount': f'{len(self.results)}/{utils.SOLVE_COUNT[utils.EVENTS[event]]}',
            'resultFinal': self.resultFinal,
            'currentResult': utils.resultToString(self.currentResult)
        }
        return dictCompetitor

    def toFullDict(self, rank):
        dictCompetitor = {
            'rank': rank,
            'name': self.name,
            'countryFlag': utils.getFlagURL(self.country),
            'results': [result.toDict() for result in self.results],
            'bpa': self.bpa.toDictBPAWPA() if len(self.results) == 4 else None,
            'wpa': self.wpa.toDictBPAWPA() if len(self.results) == 4 else None
        }
        return dictCompetitor

    def getFact(self):
        if self.recordFact == '' and self.rankingFact == '':
            return self.preparedFact
        elif self.recordFact == '':
            return self.rankingFact
        elif self.rankingFact == '':
            return self.recordFact
        else:
            return '\n'.join([self.rankingFact, self.recordFact])

    def updateRecordFact(self):
        oldRecordFact = self.recordFact
        if len(self.results) != utils.SOLVE_COUNT[utils.EVENTS[self.event]] - 1:
            self.recordFact = ''
        elif self.bpa is None or self.bpa.tag == '' or self.bpa.tag == self.wpa.tag:
            self.recordFact = ''
        else:
            targets = []
            if self.bpa.tag in ['WR'] and self.wpa.tag not in ['WR'] and self.recordsAverage['WR'] is not None:
                targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['WR'], self.event)), 'for WR average'))
            if self.bpa.tag in ['CR', 'WR'] and self.wpa.tag not in ['CR', 'WR'] and self.recordsAverage['CR'] is not None:
                targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['CR'], self.event)), 'for CR average'))
            if self.bpa.tag in ['NR', 'CR', 'WR'] and self.wpa.tag not in ['NR', 'CR', 'WR'] and self.recordsAverage['NR'] is not None:
                targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['NR'], self.event)), 'for NR average'))
            if self.bpa.tag in ['PR', 'NR', 'CR', 'WR'] and self.wpa.tag not in ['PR', 'NR', 'CR', 'WR'] and self.recordsAverage['PR'] is not None:
                targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['PR'], self.event)), 'for PR average'))

            if len(targets) == 0:
                self.recordFact = ''
            else:
                # Same target for two tiers (for example PR average equal to the NR average): keep the highest one
                targets = [target for i, target in enumerate(targets) if i == 0 or target[0] != targets[i - 1][0]]
                self.recordFact = 'Needs ' + ', '.join([f'{result} {label}' for (result, label) in targets])
        if self.recordFact != oldRecordFact:
            self.factUpdated = True

    # Rounds are ranked by (average, best single), and a tie is enough to take a place.
    # Every ranking condition below is a comparison between these (average, single) pairs.
    def rankingEdge(self):
        # Best result this competitor can still reach. Exact once finished. Otherwise: the BPA with a 0.00 single, which wins any tie-break
        return (self.bpa.result, self.bestResult if self.resultFinal else 0)

    def rankingWorst(self):
        # Worst result this competitor can still end up with: the WPA, keeping the best single already done
        return (self.wpa.result, self.bestResult)

    def getTargetAgainst(self, rival):
        # Result needed on the last solve to tie or beat the rival's best reachable result.
        # None if it's already guaranteed (nothing to say) or out of reach
        edge = rival.rankingEdge()
        if self.bpa.result > edge[0] or self.rankingWorst() <= edge:
            return None
        target = utils.getTargetWithSingle(self.results, edge[0], edge[1], self.event)
        return utils.resultToString(target) if target > 0 else None

    def updateRankingFact(self, bestPotential4):
        oldRankingFact = self.rankingFact
        self.rankingFact = self.computeRankingFact(bestPotential4)
        if oldRankingFact != self.rankingFact:
            self.factUpdated = True

    def computeRankingFact(self, bestPotential4):
        # We're only interested in 3 type of facts:
        # - If someone can secure a win against everyone else's BPA
        # - If someone can secure a podium against everyone else's BPA
        # - If the top 3 have already finished, can't get beaten by anyone else's BPA (except maybe current competitor), and the current competitor has a BPA that can podium.
        #    In this case, we want to be precise on potential spots.
        # Podium of the others: nothing can be secured against someone who has no BPA yet
        podium = [competitor for competitor in bestPotential4 if competitor is not self][:3]
        if len(podium) < 3 or any(competitor.bpa is None for competitor in podium) or self.bpa.result > podium[2].bpa.result:
            return ''
        first, second, third = podium

        targets = []
        if all(competitor.resultFinal for competitor in podium):
            # Podium is finished: precise results
            for place, rival in zip(('1st', '2nd', '3rd'), podium):
                target = self.getTargetAgainst(rival)
                if target is not None:
                    targets.append((target, f'for {place} place'))
        elif utils.CRITERIA[utils.EVENTS[self.event]] == 'average':
            # Podium isn't finished: securing
            target = self.getTargetAgainst(first)
            if target is not None:
                targets.append((target, 'for 1st place' if first.resultFinal else 'to secure the win'))

            # 2nd place: only interesting if it's final (not securing): 1st is surely ahead, and 3rd can't catch up
            if second.resultFinal and first.rankingWorst() < second.rankingEdge() and third.rankingEdge() >= second.rankingEdge():
                target = self.getTargetAgainst(second)
                if target is not None:
                    targets.append((target, 'for 2nd place'))

            # 3rd place if it's final, otherwise securing the podium
            target = self.getTargetAgainst(third)
            if target is not None:
                thirdIsFinal = third.resultFinal and first.rankingWorst() < third.rankingEdge() and second.rankingWorst() < third.rankingEdge()
                targets.append((target, 'for 3rd place' if thirdIsFinal else 'to secure the podium'))

        if len(targets) == 0:
            return ''
        return 'Needs ' + ', '.join([f'{result} {label}' for (result, label) in targets])
