require 'json'
module RoomDemo
  def self.build
    m = Sketchup.active_model
    raise 'Open a clean empty model first' unless m.entities.length == 0
    data = JSON.parse(File.read(File.join(__dir__, 'room.json')))
    raise 'Expected mm' unless data['unit'] == 'mm'
    m.start_operation('Room demo', true)
    begin
      data.fetch('boxes').each do |name,*xyz|
        x,y,z,u,v,w = xyz.map(&:mm)
        raise name unless x<u && y<v && z<w
        g = m.entities.add_group
        g.name = name
        f = g.entities.add_face([x,y,z],[u,y,z],[u,v,z],[x,v,z])
        f.reverse! if f.normal.z < 0
        f.pushpull(w-z)
        g.material = name.start_with?('Wall','Lintel') ? '#EEE6D7' : (name=='Floor' ? '#ABA39A' : '#AB7144')
        raise name unless g.manifold? && (g.bounds.max.z-w).abs < 0.01.mm
      end
      m.active_view.zoom_extents
      m.commit_operation
    rescue StandardError
      m.abort_operation
      raise
    end
    puts 'Room ready. Save As a new SKP.'
  end
end
RoomDemo.build
