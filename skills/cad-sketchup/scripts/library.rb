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
      end
      m.active_view.zoom_extents
      m.commit_operation
    rescue StandardError
      m.abort_operation
      raise
    end
    puts 'Save As a new SKP.'
  end
end
CadSketchupReadingRoom.build
