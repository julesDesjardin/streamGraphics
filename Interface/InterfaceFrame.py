import tkinter as tk
import tkinter.messagebox
from Common import utils, WCIFParse


class InterfaceFrame:

    def __init__(self, root, wcif, datastream, results, region, customTexts, customImages, buttonRows, buttonCols):

        self.emptyPixel = tk.PhotoImage(width=1, height=1)

        self.root = root
        self.wcif = wcif
        self.datastream = datastream
        self.region = region
        self.customTexts = customTexts
        self.customImages = customImages
        self.buttonRows = buttonRows
        self.buttonCols = buttonCols
        self.activeCuber = ''
        self.results = results

        frameWidth = 2 * utils.FRAME_THICKNESS + (self.buttonCols + 1) * \
            (utils.BUTTON_WIDTH + 2 * utils.BUTTON_PADX + 2 * utils.BUTTON_THICKNESS + 3)
        frameHeight = 2 * utils.FRAME_THICKNESS + utils.LABEL_HEIGHT + \
            (self.buttonRows + 2) * (utils.BUTTON_HEIGHT + 2 * utils.BUTTON_PADY + 2 * utils.BUTTON_THICKNESS + 3)
        self.frame = tk.Frame(self.root, highlightbackground='black',
                              highlightthickness=utils.FRAME_THICKNESS, width=frameWidth, height=frameHeight)
        self.frame.grid_propagate(0)
        self.frame.grid_rowconfigure(0, minsize=utils.LABEL_HEIGHT)

        self.cleanButton = tk.Button(self.frame)
        self.cleanButton.configure(text=f'Clean', image=self.emptyPixel, compound='c', width=utils.BUTTON_WIDTH, height=utils.BUTTON_HEIGHT,
                                   command=lambda: self.buttonCommand(-1, '', '', '', ''))
        self.cleanButton.grid(column=0, row=0, columnspan=self.buttonCols)

        self.buttonFrames = []
        self.buttons = []
        self.buttonsActive = []
        self.payloads = []
        self.countries = []
        for button in range(0, self.buttonCols + 2):
            self.frame.columnconfigure(button, pad=utils.BUTTON_PADX)
        for button in range(0, self.buttonRows):
            self.frame.rowconfigure(button, pad=utils.BUTTON_PADY)

        for button in range(0, self.buttonCols * self.buttonRows):
            self.buttonFrames.append(tk.Frame(self.frame, highlightthickness=utils.BUTTON_THICKNESS))
            self.buttons.append(tk.Button(self.buttonFrames[-1], image=self.emptyPixel,
                                compound='c', width=utils.BUTTON_WIDTH, height=utils.BUTTON_HEIGHT, anchor=tk.W, justify=tk.LEFT))
            self.buttonsActive.append(False)
            self.countries.append('')
            self.payloads.append({})
            self.buttons[-1].pack()

    def getButtonPayload(self, id, event, round, seed):

        payload = {}
        if int(round) > 1:
            previousRound = int(round) - 1
        else:
            previousRound = None
        payload['previousRank'] = WCIFParse.getRoundRank(self.wcif, id, event, previousRound)
        WCAID = WCIFParse.getWCAID(self.wcif, id)
        payload['WCAID'] = WCAID
        payload['name'] = WCIFParse.getCompetitorName(self.wcif, id)
        country = WCIFParse.getCountry(self.wcif, id)
        payload['countryFlag'] = utils.getFlagURL(country)
        payload['prSingle'] = utils.resultToString(WCIFParse.getPb(self.wcif, id, event, 'single'))
        payload['prAverage'] = utils.resultToString(WCIFParse.getPb(self.wcif, id, event, 'average'))
        if self.region == 'World':
            payload['rankingSingle'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'single', 'world')}"
            payload['rankingAverage'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'average', 'world')}"
        elif self.region in utils.CONTINENTS:
            if utils.COUNTRIES[country][1] == self.region:
                payload['rankingSingle'] = f"CR: {WCIFParse.getRanking(self.wcif, id, event, 'single', 'continental')}"
                payload['rankingAverage'] = f"CR: {WCIFParse.getRanking(self.wcif, id, event, 'average', 'continental')}"
            else:
                payload['rankingSingle'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'single', 'world')}"
                payload['rankingAverage'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'average', 'world')}"
        else:
            if utils.COUNTRIES[country][0] == self.region:
                payload['rankingSingle'] = f"NR: {WCIFParse.getRanking(self.wcif, id, event, 'single', 'national')}"
                payload['rankingAverage'] = f"NR: {WCIFParse.getRanking(self.wcif, id, event, 'average', 'national')}"
            else:
                payload['rankingSingle'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'single', 'world')}"
                payload['rankingAverage'] = f"WR: {WCIFParse.getRanking(self.wcif, id, event, 'average', 'world')}"
        payload['seed'] = seed
        payload['previousSingle'] = utils.resultToString(WCIFParse.getRoundResult(self.wcif, id, event, previousRound, 'single'))
        payload['previousAverage'] = utils.resultToString(WCIFParse.getRoundResult(self.wcif, id, event, previousRound, 'average'))
        if WCAID in self.customTexts[utils.EVENTS[event]]:
            payload['fact'] = self.customTexts[utils.EVENTS[event]][WCAID]
        else:
            payload['fact'] = ''
        if WCAID in self.customImages:
            payload['image'] = self.customImages[WCAID]
        else:
            payload['image'] = WCIFParse.getAvatar(self.wcif, id)

        return payload

    def buttonCommand(self, buttonIndex, id, event, round, seed):
        for index in range(len(self.buttons)):
            if index == buttonIndex:
                self.buttonFrames[index].configure(highlightbackground='black')
                self.buttons[index].configure(relief=tk.SUNKEN)
            else:
                self.buttonFrames[index].configure(highlightbackground='white')
                self.buttons[index].configure(relief=tk.RAISED)

        if buttonIndex == -1:
            return

        payloadToSend = {}
        payloadToSend['Card'] = self.payloads[buttonIndex]

        if self.results is not None:
            with self.results.sendLock:
                self.results.focusedCompetitor = WCIFParse.getRegistrantId(self.wcif, id)
                for competitor in self.results.allCompetitors:
                    if competitor.id == WCIFParse.getRegistrantId(self.wcif, id):
                        payloadToSend['CardResults'] = competitor

                utils.sendPayload(self.datastream, payloadToSend)

    def configureButton(self, buttonIndex, event, round, competitor, visible, row, column, bg, fg):
        if not visible:
            self.buttonFrames[buttonIndex].grid_forget()
            self.buttonsActive[buttonIndex] = False
        else:
            if int(round) > 1:
                previousRound = int(round) - 1
            else:
                previousRound = None
            id = competitor[0]
            seed = competitor[1]
            name = competitor[2]
            country = WCIFParse.getCountry(self.wcif, id)
            previousRank = WCIFParse.getRoundRank(self.wcif, id, event, previousRound)
            extraButtonText = f'Seed {seed}'
            if previousRank is not None:
                extraButtonText = extraButtonText + f', Placed {previousRank}'
            self.buttons[buttonIndex].configure(text=f'{name}\n{extraButtonText}', bg=bg, fg=fg,
                                                command=lambda: self.buttonCommand(buttonIndex, id, event, round, seed))
            self.buttonFrames[buttonIndex].grid(row=row, column=column)
            self.buttonsActive[buttonIndex] = True
            self.countries[buttonIndex] = country
            self.payloads[buttonIndex] = self.getButtonPayload(id, event, round, seed)

    def showFrame(self):
        self.frame.grid(column=0, row=0)

    def hideFrame(self):
        self.frame.grid_forget()
