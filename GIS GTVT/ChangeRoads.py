def a(x):
 if x == 'residential':
  return 'Đường phố'
 elif x=='primary':
  return 'Đường chính'
 elif x=='secondary':
  return 'Đường cấp 2'
 elif x=='tertiary':
  return 'Đường cấp 3'
 elif x=='service':
  return 'Đường chuyên dụng'
 elif x=='motorway':
  return 'Đường cao tốc'
 elif x in 'track;track_grade1':
  return 'Đường bê tông'
 elif x=='cycleway':
  return 'Đường xep đạp'
 elif x in 'living_street;pedestrian':
  return 'Phố đi bộ'
 elif x=='path':
  return 'lối mở'
 elif x=='steps':
  return 'Bậc thang'
 elif x=='track_grade2':
  return 'Đường mòn dễ đi'
 elif x=='track_grade3':
  return 'Đường mòn hơi khó đi'
 elif x=='track_grade4':
  return 'Đường mòn khó đi'
 elif x=='track_grade5':
  return 'Đường mòn rất khó đi'
 elif x=='trunk':
  return 'Quốc lộ'
 elif 'link' in x:
  return 'Đường nối'
 elif x in 'unclassified;unknown':
  return 'Đường chưa rõ'
 else:
  return x