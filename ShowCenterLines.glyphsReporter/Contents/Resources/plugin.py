# encoding: utf-8

###########################################################################################################
#
#
# Reporter Plugin
#
# Read the docs:
# https://github.com/schriftgestalt/GlyphsSDK/tree/master/Python%20Templates/Reporter
#
#
###########################################################################################################

import objc
from math import isinf, radians, tan
from Cocoa import NSMidX, NSMidY, NSMakePoint, NSPoint, NSColor, NSBezierPath
from GlyphsApp import Glyphs
from GlyphsApp.plugins import ReporterPlugin
if Glyphs.versionNumber >= 3:
	from GlyphsApp import GSGuide, GSHandle, GSNode, GSAnchor, GSComponent
else:
	from GlyphsApp import GSGuideLine as GSGuide


class ShowCenterLines(ReporterPlugin):

	@objc.python_method
	def settings(self):
		self.menuName = Glyphs.localize({
			'en': 'Center Lines',
			'de': 'Mittellinien',
			'es': 'lineas centrales',
			'fr': 'lignes centrales',
		})

	@objc.python_method
	def italicize(self, thisPoint, italicAngle=0.0, pivotalY=0.0):
		"""
		Returns the italicized position of an NSPoint 'thisPoint'
		for a given angle 'italicAngle' and the pivotal height 'pivotalY',
		around which the italic slanting is executed, usually half x-height.
		Usage: myPoint = italicize(myPoint, 10, xHeight * 0.5)
		"""
		x = thisPoint.x
		yOffset = thisPoint.y - pivotalY  # vertical distance from pivotal point
		italicAngleRad = radians(italicAngle)  # math.tan needs radians
		tangens = tan(italicAngleRad)
		horizontalDeviance = tangens * yOffset  # horizontal shift caused by the slant
		x += horizontalDeviance  # x of point that is yOffset from pivotal point
		return NSPoint(x, thisPoint.y)

	@objc.python_method
	def boundsOfSelectionWithHandles(self, selection):
		"""
		Bounds of nodes, anchors, components and handles (extra nodes) in the selection,
		as (minX, minY, maxX, maxY). Needed because layer.selectionBounds is unusable
		as soon as a GSHandle is selected.
		"""
		points = []
		for item in selection:
			if isinstance(item, (GSHandle, GSNode, GSAnchor)):
				points.append(item.position)
			elif isinstance(item, GSComponent):
				bounds = item.bounds
				points.append(bounds.origin)
				points.append(NSMakePoint(bounds.origin.x + bounds.size.width, bounds.origin.y + bounds.size.height))
		xValues = [point.x for point in points]
		yValues = [point.y for point in points]
		return min(xValues), min(yValues), max(xValues), max(yValues)

	@objc.python_method
	def middleOfLayerSelection(self, layer):
		if Glyphs.versionNumber >= 3:
			selection = tuple(layer.selection)
			if any(isinstance(item, GSHandle) for item in selection):
				minX, minY, maxX, maxY = self.boundsOfSelectionWithHandles(selection)
				return NSMakePoint((minX + maxX) * 0.5, (minY + maxY) * 0.5)
		bounds = layer.selectionBounds
		x = NSMidX(bounds)
		y = NSMidY(bounds)
		return NSMakePoint(x, y)

	@objc.python_method
	def background(self, layer):
		if not layer.selection:
			return
		NSColor.disabledControlTextColor().set()
		if Glyphs.versionNumber >= 3:
			angle = layer.italicAngle
		else:
			angle = layer.italicAngle()

		x, y = self.middleOfLayerSelection(layer)
		if isinf(x) or isinf(y):
			return

		cross = NSBezierPath.bezierPath()
		if angle != 0:
			cross.moveToPoint_(self.italicize(NSPoint(x, y - 5000), italicAngle=angle, pivotalY=y))
			cross.lineToPoint_(self.italicize(NSPoint(x, y + 5000), italicAngle=angle, pivotalY=y))
		else:
			cross.moveToPoint_(NSPoint(x, y - 5000))
			cross.lineToPoint_(NSPoint(x, y + 5000))
		cross.moveToPoint_(NSPoint(x - 5000, y))
		cross.lineToPoint_(NSPoint(x + 5000, y))
		cross.setLineWidth_(1.0 / self.getScale())
		# dash:
		# cross.setLineDash_count_phase_((2.0 / self.getScale(),1.0 / self.getScale()), 2, 0)

		cross.stroke()

	@objc.python_method
	def conditionalContextMenus(self):
		menuItems = []
		font = Glyphs.font
		if font and len(font.selectedLayers) == 1:
			layer = font.selectedLayers[0]

			# Exactly one object is selected and it’s an anchor
			if layer.selection:
				# Return context menu item
				menuItems.append({
					'name': Glyphs.localize({
						'en': 'Add Center Lines as Guides',
						'de': 'Mittellinien als Hilfslinien hinzufügen',
						'es': 'Añadir lineas centrales como guías',
						'fr': 'Ajouter lignes centrales comme repères',
					}),
					'action': self.addCenterGuides_
				})
		return menuItems

	@objc.python_method
	def guideAtPointWithAngle(self, point, angle):
		try:
			g = GSGuide()
			g.position = point
			g.angle = angle
			return g
		except Exception as e:
			self.logToConsole("guideAtPointWithAngle: %s" % e)
			return None

	def addCenterGuides_(self, sender=None):
		if not Glyphs.font or len(Glyphs.font.selectedLayers) != 1:
			return
		layer = Glyphs.font.selectedLayers[0]
		if not layer.selection:
			return
		center = self.middleOfLayerSelection(layer)
		if Glyphs.versionNumber >= 3:
			angle = layer.italicAngle
		else:
			angle = layer.italicAngle()
		italicAngle = 90 - angle

		guides = [self.guideAtPointWithAngle(center, italicAngle), self.guideAtPointWithAngle(center, 0)]
		if Glyphs.versionNumber >= 3:
			layer.guides.extend(guides)
		else:
			layer.guideLines.extend(guides)

		# enable View > Show Guides:
		if Glyphs.versionNumber >= 4.0:
			Glyphs.defaults["GSShowGuides"] = 1
		elif Glyphs.versionNumber >= 3.0:
			Glyphs.defaults["showGuides"] = 1
		else:
			Glyphs.defaults["showGuidelines"] = 1

	@objc.python_method
	def __file__(self):
		"""Please leave this method unchanged"""
		return __file__
