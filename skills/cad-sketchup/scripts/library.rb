require 'json'

module CadSketchupReadingRoom
  def self.box(group, x, y, z, w, d, h, color)
    part = group.add_group
    pts = [[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]].map { |p| p.map(&:mm) }
    face = part.entities.add_face(pts)
    face.reverse! if face.normal.z < 0
    face.pushpull(h.mm)
    part.material = color
    raise 'Invalid solid' unless part.manifold?
  end

  def self.build
    m = Sketchup.active_model
    raise 'Use a new empty model' unless m.entities.length.zero? && m.active_path.nil?
    data = JSON.parse(File.read(File.join(__dir__, 'library.json'), encoding: 'UTF-8'))
    raise 'Expected mm' unless data['unit'] == 'mm'
    m.start_operation('Reading room', true)
    begin
      wood, steel = '#B87948', '#285355'
      glass = m.materials.add('Library window')
      glass.color = '#85BDCA'
      glass.alpha = 0.35
      tags = {'Floor'=>'A-Floor','Wall'=>'A-Wall','Lintel'=>'A-Wall','Glass'=>'A-Glass',
              'Shelf'=>'I-Furniture','Table'=>'I-Furniture','Chair'=>'I-Furniture'}
      defs = {}
      data.fetch('items').each_with_index do |(kind,x,y,z,w,d,h,angle), index|
        raise 'Invalid size' unless [w,d,h].min.positive?
        defn = defs[[kind,w,d,h]] ||= begin
          item = m.definitions.add("Library-#{kind}")
          e = item.entities
          case kind
          when 'Chair', 'Table'
            top = kind == 'Chair' ? 420 : h-40
            box(e,0,0,top,w,d,40,wood)
            box(e,0,0,460,w,40,h-460,steel) if kind == 'Chair'
            [20,w-60].product([20,d-60]).each { |a,b| box(e,a,b,0,40,40,top,steel) }
          when 'Shelf'
            [0,d-30].each { |a| box(e,0,a,0,w,30,h,wood) }
            6.times { |i| box(e,0,30,i*(h-30)/5.0,w,d-60,30,wood) }
          else
            color = {'Floor'=>'#D0C2AE','Glass'=>glass,'Wall'=>'#F5EBDD','Lintel'=>'#F5EBDD'}.fetch(kind)
            box(e,0,0,0,w,d,h,color)
          end
          item
        end
        origin = [x.mm, y.mm, z.mm]
        tr = Geom::Transformation.translation(origin)
        turn = Geom::Transformation.rotation([(w/2.0).mm,(d/2.0).mm,0],Z_AXIS,angle.degrees)
        inst = m.entities.add_instance(defn,tr*turn)
        inst.name = "#{kind}-#{index+1}"
        inst.layer = m.layers.add(tags.fetch(kind)) # geometry inside stays Untagged
      end
      m.shadow_info['UseSunForAllShading'] = true
      m.shadow_info['Light'] = 36
      m.shadow_info['Dark'] = 73
      wide, deep = data['width'].mm, data['depth'].mm
      centre = Geom::Point3d.new(wide/2, deep/2, 0)
      eye = Geom::Point3d.new(wide/2, -wide*0.45, wide*1.3)
      m.active_view.camera = Sketchup::Camera.new(eye, centre, Z_AXIS, true, 45.0)
      # No zoom_extents here: in a hidden window it frames the wrong area.
      m.pages.add('Overview')
      eye = Geom::Point3d.new(wide/2, 300.mm, 1600.mm)
      m.active_view.camera = Sketchup::Camera.new(eye, Geom::Point3d.new(wide/2, deep, 1200.mm), Z_AXIS, true, 60.0)
      m.pages.add('Entrance')
      m.pages.selected_page = m.pages['Overview']
      m.commit_operation
    rescue StandardError
      m.abort_operation
      raise
    end
    puts 'Save As a new SKP.'
  end
end
CadSketchupReadingRoom.build
